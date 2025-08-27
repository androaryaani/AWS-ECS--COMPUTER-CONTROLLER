import cv2
import numpy as np
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import time
import boto3
from botocore.exceptions import ClientError, NoCredentialsError
import face_recognition
import os
from cvzone.HandTrackingModule import HandDetector
from datetime import datetime
import json
from PIL import Image, ImageTk

class AWSComputerVisionApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("AWS EC2 Computer Vision Controller")
        self.root.geometry("1200x700")
        self.root.configure(bg='#f0f0f0')
        
        # Initialize components
        self.camera = None
        self.hand_detector = HandDetector(detectionCon=0.8, maxHands=2)
        self.face_authenticated = False
        self.authentic_face_encoding = None
        self.running = False
        self.system_paused = False
        self.camera_feed_active = False
        
        # Camera feed settings
        self.camera_width = 400
        self.camera_height = 300
        
        # AWS Configuration
        self.aws_config = {
            'region': 'ap-south-1',
            'instance_type': 't2.micro',
            'ami_id': 'ami-0d0ad8bb301edb745'
        }
        
        # Camera feed variables
        self.camera_label = None
        self.camera_thread = None
        self.show_camera_feed = False
        
        # AWS EC2 client
        self.ec2_client = None
        self.ec2_resource = None
        
        # Instance management
        self.running_instances = []
        self.stopped_instances = []
        self.terminated_instances = []
        
        # Log management
        self.log_lines = []
        self.max_log_lines = 6
        
        # UI Components
        self.setup_ui()
        
        # Load or create authentic face
        self.load_authentic_face()
        
        # Initialize AWS
        self.initialize_aws()
        
        # Start instance monitoring
        self.start_instance_monitoring()
        
    def setup_ui(self):
        """Setup the user interface with improved styling"""
        # Configure styles
        style = ttk.Style()
        style.configure("Title.TLabel", font=("Arial", 16, "bold"), foreground="#2c3e50")
        style.configure("Header.TLabel", font=("Arial", 11, "bold"), foreground="#34495e")
        style.configure("Status.TLabel", font=("Arial", 9))
        style.configure("Instruction.TLabel", font=("Arial", 8))
        style.configure("Stats.TLabel", font=("Arial", 9, "bold"))
        style.configure("TButton", font=("Arial", 8))
        style.configure("TLabelframe.Label", font=("Arial", 10, "bold"), foreground="#2c3e50")
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        main_frame.configure(style="TFrame")
        
        # Title
        title_label = ttk.Label(main_frame, text="AWS EC2 Computer Vision Controller", 
                               style="Title.TLabel")
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 15))
        
        # Top Panel - Status and Controls
        top_panel = ttk.Frame(main_frame)
        top_panel.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Status frame
        status_frame = ttk.LabelFrame(top_panel, text="System Status", padding="8")
        status_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        
        self.camera_status = ttk.Label(status_frame, text="Camera: OFF", 
                                      style="Status.TLabel", foreground="red")
        self.camera_status.grid(row=0, column=0, sticky=tk.W, pady=(0, 3))
        
        self.auth_status = ttk.Label(status_frame, text="Authentication: Not Verified", 
                                    style="Status.TLabel", foreground="red")
        self.auth_status.grid(row=1, column=0, sticky=tk.W, pady=(0, 3))
        
        self.system_status = ttk.Label(status_frame, text="System: Ready", 
                                      style="Status.TLabel", foreground="blue")
        self.system_status.grid(row=2, column=0, sticky=tk.W)
        
        # Control buttons
        control_frame = ttk.LabelFrame(top_panel, text="Controls", padding="8")
        control_frame.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 5))
        
        button_frame1 = ttk.Frame(control_frame)
        button_frame1.grid(row=0, column=0, pady=(0, 3))
        
        self.start_button = ttk.Button(button_frame1, text="Start", command=self.start_system, width=8)
        self.start_button.grid(row=0, column=0, padx=(0, 3))
        
        self.stop_button = ttk.Button(button_frame1, text="Stop", command=self.stop_system, state="disabled", width=8)
        self.stop_button.grid(row=0, column=1, padx=(0, 3))
        
        self.setup_face_button = ttk.Button(button_frame1, text="Setup Face", command=self.setup_authentic_face, width=10)
        self.setup_face_button.grid(row=0, column=2, padx=(0, 3))
        
        button_frame2 = ttk.Frame(control_frame)
        button_frame2.grid(row=1, column=0)
        
        self.resume_button = ttk.Button(button_frame2, text="Resume", command=self.resume_system, state="disabled", width=8)
        self.resume_button.grid(row=0, column=0, padx=(0, 3))
        
        self.toggle_camera_button = ttk.Button(button_frame2, text="Toggle Cam", command=self.toggle_camera_feed, width=10)
        self.toggle_camera_button.grid(row=0, column=1, padx=(0, 3))
        
        # AWS Configuration
        config_frame = ttk.LabelFrame(top_panel, text="AWS Config", padding="8")
        config_frame.grid(row=0, column=2, sticky=(tk.W, tk.E))
        
        # Region
        ttk.Label(config_frame, text="Region:", style="Instruction.TLabel").grid(row=0, column=0, sticky=tk.W)
        self.region_var = tk.StringVar(value=self.aws_config['region'])
        region_combo = ttk.Combobox(config_frame, textvariable=self.region_var, width=12, font=("Arial", 8))
        region_combo['values'] = ('ap-south-1', 'us-east-1', 'us-west-2', 'eu-west-1', 'ap-northeast-1')
        region_combo.grid(row=0, column=1, padx=(3, 0), sticky=tk.W)
        
        # Instance Type
        ttk.Label(config_frame, text="Instance:", style="Instruction.TLabel").grid(row=1, column=0, sticky=tk.W, pady=(3, 0))
        self.instance_type_var = tk.StringVar(value=self.aws_config['instance_type'])
        instance_combo = ttk.Combobox(config_frame, textvariable=self.instance_type_var, width=12, font=("Arial", 8))
        instance_combo['values'] = ('t2.micro', 't3.micro', 't2.small', 't3.small', 't2.medium')
        instance_combo.grid(row=1, column=1, padx=(3, 0), pady=(3, 0), sticky=tk.W)
        
        # Save Config Button
        save_config_button = ttk.Button(config_frame, text="Save", command=self.save_aws_config, width=6)
        save_config_button.grid(row=2, column=0, columnspan=2, pady=(5, 0))
        
        # Instructions
        instructions_frame = ttk.LabelFrame(top_panel, text="Gesture Controls", padding="8")
        instructions_frame.grid(row=0, column=3, sticky=(tk.W, tk.E), padx=(0, 5))
        
        instructions = [
            "Right Hand ✋: Launch",
            "Left Hand 🤚: Terminate", 
            "Both Hands ✋🤚: Terminate ALL",
            "Both Thumbs Up 👍👍: Start",
            "Both Thumbs Down 👎👎: Stop",
            "Both Victory ✌✌: Launch 2",
            "Both Fists ✊✊: Pause"
        ]
        
        for i, instruction in enumerate(instructions):
            ttk.Label(instructions_frame, text=f"• {instruction}", 
                     style="Instruction.TLabel").grid(row=i, column=0, sticky=tk.W, pady=0)
        
        # Configure column weights for top panel
        top_panel.columnconfigure(0, weight=1)
        top_panel.columnconfigure(1, weight=1)
        top_panel.columnconfigure(2, weight=1)
        top_panel.columnconfigure(3, weight=2)
        
        # Middle Panel - Camera Feed and Instance Management
        middle_panel = ttk.Frame(main_frame)
        middle_panel.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        # Camera Feed Frame
        camera_frame = ttk.LabelFrame(middle_panel, text="Camera Feed", padding="8")
        camera_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        
        # Camera controls
        camera_control_frame = ttk.Frame(camera_frame)
        camera_control_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 3))
        
        ttk.Label(camera_control_frame, text="W:", font=("Arial", 8)).grid(row=0, column=0, padx=(0, 2))
        self.width_var = tk.StringVar(value=str(self.camera_width))
        width_spin = ttk.Spinbox(camera_control_frame, from_=200, to=600, increment=50, 
                                textvariable=self.width_var, width=5, font=("Arial", 8))
        width_spin.grid(row=0, column=1, padx=(0, 5))
        
        ttk.Label(camera_control_frame, text="H:", font=("Arial", 8)).grid(row=0, column=2, padx=(0, 2))
        self.height_var = tk.StringVar(value=str(self.camera_height))
        height_spin = ttk.Spinbox(camera_control_frame, from_=150, to=450, increment=50, 
                                 textvariable=self.height_var, width=5, font=("Arial", 8))
        height_spin.grid(row=0, column=3, padx=(0, 5))
        
        apply_size_button = ttk.Button(camera_control_frame, text="Apply", command=self.apply_camera_size, width=6)
        apply_size_button.grid(row=0, column=4, padx=(0, 5))
        
        self.camera_label = ttk.Label(camera_frame, text="Camera feed will appear here\nwhen system is active", 
                                     font=("Arial", 9), foreground="#7f8c8d")
        self.camera_label.grid(row=1, column=0)
        
        # Instance Dashboard
        dashboard_frame = ttk.LabelFrame(middle_panel, text="Instance Dashboard", padding="8")
        dashboard_frame.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Dashboard Control Buttons
        dashboard_control_frame = ttk.Frame(dashboard_frame)
        dashboard_control_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 3))
        
        refresh_button = ttk.Button(dashboard_control_frame, text="Refresh", command=self.refresh_instances, width=8)
        refresh_button.grid(row=0, column=0, padx=(0, 3))
        
        # Running Instances
        running_frame = ttk.LabelFrame(dashboard_frame, text="Running Instances", padding="3")
        running_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 3))
        
        self.running_listbox = tk.Listbox(running_frame, height=3, font=("Courier", 8))
        self.running_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E))
        
        running_scroll = ttk.Scrollbar(running_frame, orient="vertical", command=self.running_listbox.yview)
        running_scroll.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.running_listbox.configure(yscrollcommand=running_scroll.set)
        
        # Stopped Instances
        stopped_frame = ttk.LabelFrame(dashboard_frame, text="Stopped Instances", padding="3")
        stopped_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, 3))
        
        self.stopped_listbox = tk.Listbox(stopped_frame, height=3, font=("Courier", 8))
        self.stopped_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E))
        
        stopped_scroll = ttk.Scrollbar(stopped_frame, orient="vertical", command=self.stopped_listbox.yview)
        stopped_scroll.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.stopped_listbox.configure(yscrollcommand=stopped_scroll.set)
        
        # Instance Stats
        stats_frame = ttk.LabelFrame(dashboard_frame, text="Statistics", padding="3")
        stats_frame.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(0, 3))
        
        self.stats_running = ttk.Label(stats_frame, text="Active: 0", 
                                      style="Stats.TLabel")
        self.stats_running.grid(row=0, column=0, sticky=tk.W)
        
        self.stats_stopped = ttk.Label(stats_frame, text="Stopped: 0", 
                                      style="Stats.TLabel")
        self.stats_stopped.grid(row=1, column=0, sticky=tk.W)
        
        self.last_action = ttk.Label(stats_frame, text="Last: None", 
                                    style="Stats.TLabel", foreground="blue")
        self.last_action.grid(row=2, column=0, sticky=tk.W)
        
        # Configure column weights for middle panel
        middle_panel.columnconfigure(0, weight=2)
        middle_panel.columnconfigure(1, weight=1)
        middle_panel.rowconfigure(0, weight=1)
        
        # Bottom Panel - Log queue (only 6 lines)
        log_frame = ttk.LabelFrame(main_frame, text="System Logs (Last 6 entries)", padding="8")
        log_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Log control buttons
        log_control_frame = ttk.Frame(log_frame)
        log_control_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 3))
        
        clear_log_button = ttk.Button(log_control_frame, text="Clear Logs", command=self.clear_logs, width=10)
        clear_log_button.grid(row=0, column=0, padx=(0, 5))
        
        # Log text area (only 6 lines) with white background for maximum color visibility
        self.log_text = tk.Text(log_frame, height=6, width=120, font=("Courier", 9, "bold"),
                               bg="white", fg="black", insertbackground="black",
                               selectbackground="#0078d4", selectforeground="white")
        self.log_text.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        log_scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        log_scroll.grid(row=1, column=1, sticky=(tk.N, tk.S))
        self.log_text.configure(yscrollcommand=log_scroll.set)
        
        # Configure tags with high contrast colors on white background
        self.log_text.tag_configure("INFO", foreground="#0066CC", font=("Courier", 9, "bold"))  # Blue
        self.log_text.tag_configure("SUCCESS", foreground="#008800", font=("Courier", 9, "bold"))  # Green
        self.log_text.tag_configure("ERROR", foreground="#CC0000", font=("Courier", 9, "bold"))  # Red
        self.log_text.tag_configure("ACTION", foreground="#FF6600", font=("Courier", 9, "bold"))  # Orange
        self.log_text.tag_configure("WARNING", foreground="#CC8800", font=("Courier", 9, "bold"))  # Dark Yellow
        self.log_text.tag_configure("DEBUG", foreground="#8800CC", font=("Courier", 9, "bold"))  # Purple
        self.log_text.tag_configure("SECURITY", foreground="#CC0088", font=("Courier", 9, "bold"))  # Pink
        self.log_text.tag_configure("AWS", foreground="#FF4400", font=("Courier", 9, "bold"))  # AWS Orange
        self.log_text.tag_configure("CAMERA", foreground="#008888", font=("Courier", 9, "bold"))  # Teal
        self.log_text.tag_configure("GESTURE", foreground="#0088CC", font=("Courier", 9, "bold"))  # Cyan
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)
        camera_frame.columnconfigure(0, weight=1)
        camera_frame.rowconfigure(1, weight=1)
        dashboard_frame.columnconfigure(0, weight=1)
        running_frame.columnconfigure(0, weight=1)
        stopped_frame.columnconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(1, weight=1)
        
    def apply_camera_size(self):
        """Apply camera feed size changes with validation"""
        try:
            width = int(self.width_var.get())
            height = int(self.height_var.get())
            
            # Validate camera dimensions with corrected ranges
            if not (200 <= width <= 800):
                self.log_message("Camera width must be 200-800px", "WARNING")
                self.width_var.set(str(self.camera_width))  # Reset to current value
                return
                
            if not (150 <= height <= 450):  # Fixed height range
                self.log_message("Camera height must be 150-450px", "WARNING")
                self.height_var.set(str(self.camera_height))  # Reset to current value
                return
            
            self.camera_width = width
            self.camera_height = height
            self.log_message(f"Camera size applied: {width}x{height}", "CAMERA")
            
        except ValueError as e:
            self.log_message("Invalid camera size values", "ERROR")
        except Exception as e:
            self.log_message(f"Camera size error: {str(e)}", "ERROR")
            
    def validate_aws_config(self, region, instance_type):
        """Validate AWS configuration inputs"""
        valid_regions = [
            'us-east-1', 'us-east-2', 'us-west-1', 'us-west-2',
            'ap-south-1', 'ap-northeast-1', 'ap-northeast-2', 'ap-southeast-1', 'ap-southeast-2',
            'eu-west-1', 'eu-west-2', 'eu-west-3', 'eu-central-1',
            'ca-central-1', 'sa-east-1'
        ]
        
        valid_instance_types = [
            't2.micro', 't2.small', 't2.medium', 't2.large',
            't3.micro', 't3.small', 't3.medium', 't3.large',
            't3a.micro', 't3a.small', 't3a.medium'
        ]
        
        if region not in valid_regions:
            self.log_message(f"Invalid AWS region: {region}", "SECURITY")
            return False
            
        if instance_type not in valid_instance_types:
            self.log_message(f"Invalid instance type: {instance_type}", "SECURITY")
            return False
            
        return True
    
    def save_aws_config(self):
        """Save AWS configuration with validation"""
        region = self.region_var.get().strip()
        instance_type = self.instance_type_var.get().strip()
        
        # Validate inputs
        if not self.validate_aws_config(region, instance_type):
            self.log_message("AWS config validation failed", "ERROR")
            return
        
        self.aws_config['region'] = region
        self.aws_config['instance_type'] = instance_type
        self.aws_config['ami_id'] = self.ami_id_var.get() if hasattr(self, 'ami_id_var') else self.aws_config['ami_id']
        
        # Reinitialize AWS with new configuration
        self.initialize_aws()
        
        self.log_message(f"AWS config saved: {region}, {instance_type}", "AWS")
        
    def clear_logs(self):
        """Clear the log text area"""
        self.log_lines = []
        self.log_text.delete(1.0, tk.END)
        self.log_message("Logs cleared", "INFO")
        
    def refresh_instances(self):
        """Manually refresh instance lists"""
        self.log_message("Refreshing instances...", "INFO")
        self.update_instance_lists()
        self.log_message("Instances refreshed", "SUCCESS")
        
    def toggle_camera_feed(self):
        """Toggle camera feed display"""
        self.show_camera_feed = not self.show_camera_feed
        if self.show_camera_feed and self.running:
            self.log_message("Camera feed enabled", "INFO")
        elif not self.show_camera_feed:
            self.log_message("Camera feed disabled", "INFO")
            
    def update_camera_feed(self, frame):
        """Update the camera feed in the UI"""
        if not self.show_camera_feed or not self.camera_label:
            return
            
        try:
            # Convert frame to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Resize frame to fit in UI
            h, w = rgb_frame.shape[:2]
            aspect_ratio = w / h
            
            # Set max dimensions
            max_width = self.camera_width
            max_height = self.camera_height
            
            if aspect_ratio > 1:  # Width > Height
                new_width = min(max_width, w)
                new_height = int(new_width / aspect_ratio)
            else:  # Height >= Width
                new_height = min(max_height, h)
                new_width = int(new_height * aspect_ratio)
                
            resized_frame = cv2.resize(rgb_frame, (new_width, new_height))
            
            # Convert to PIL Image and then to PhotoImage
            pil_image = Image.fromarray(resized_frame)
            photo = ImageTk.PhotoImage(pil_image)
            
            # Update label
            self.camera_label.configure(image=photo, text="")
            self.camera_label.image = photo  # Keep a reference
            
        except Exception as e:
            self.log_message(f"Camera feed error: {str(e)}", "ERROR")
            
    def log_message(self, message, level="INFO"):
        """Add message to log queue with enhanced color coding and validation"""
        # Input validation
        if not isinstance(message, str):
            message = str(message)
        
        # Sanitize message to prevent injection
        message = message.replace('\n', ' ').replace('\r', ' ')[:200]  # Limit length
        
        # Validate log level
        valid_levels = ["INFO", "SUCCESS", "ERROR", "ACTION", "WARNING", "DEBUG", "SECURITY", "AWS", "CAMERA", "GESTURE"]
        if level not in valid_levels:
            level = "INFO"
        
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        
        # Add to log lines list
        self.log_lines.append((log_entry, level))
        
        # Keep only last 6 entries
        if len(self.log_lines) > self.max_log_lines:
            self.log_lines = self.log_lines[-self.max_log_lines:]
        
        # Update log text area safely with proper color application
        try:
            self.log_text.delete(1.0, tk.END)
            for line, line_level in self.log_lines:
                start_pos = self.log_text.index(tk.END)
                self.log_text.insert(tk.END, line)
                end_pos = self.log_text.index(tk.END)
                # Apply tag to the entire line for proper coloring
                line_start = f"{start_pos.split('.')[0]}.0"
                line_end = f"{end_pos.split('.')[0]}.end"
                self.log_text.tag_add(line_level, line_start, line_end)
            
            self.log_text.see(tk.END)
            # Force update to ensure colors are applied
            self.log_text.update_idletasks()
        except tk.TclError as e:
            print(f"Log display error: {e}")
        
        print(f"[{level}] {message}")  # Also print to console
        
    def update_last_action(self, action):
        """Update last performed action"""
        # Truncate action text if too long
        if len(action) > 20:
            action = action[:17] + "..."
        self.last_action.config(text=f"Last: {action}")
        
    def load_authentic_face(self):
        """Load authentic face encoding from file with validation"""
        face_file = "authentic_face.npy"
        
        if not os.path.exists(face_file):
            self.log_message("No authentic face found - setup required", "WARNING")
            return
            
        try:
            # Check file size for basic validation
            file_size = os.path.getsize(face_file)
            if file_size < 100 or file_size > 10000:  # Reasonable size limits
                self.log_message("Face file corrupted - invalid size", "SECURITY")
                return
                
            # Load and validate face encoding
            face_encoding = np.load(face_file)
            
            # Validate face encoding structure
            if not isinstance(face_encoding, np.ndarray) or face_encoding.shape != (128,):
                self.log_message("Invalid face encoding format", "SECURITY")
                return
                
            self.authentic_face_encoding = face_encoding
            self.log_message("Authentic face loaded successfully", "SECURITY")
            
        except (IOError, OSError) as e:
            self.log_message(f"Face file access error: {str(e)}", "ERROR")
        except Exception as e:
            self.log_message(f"Face loading error: {str(e)[:50]}", "ERROR")
            
    def setup_authentic_face(self):
        """Setup authentic face for recognition with enhanced security"""
        self.log_message("Initializing face setup...", "SECURITY")
        
        cap = None
        try:
            # Initialize camera with timeout
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                self.log_message("Camera not accessible", "ERROR")
                return
                
            # Set camera properties for better quality
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_FPS, 30)
                
            self.log_message("Camera ready - Position face in center", "CAMERA")
            
            # Allow camera to warm up
            time.sleep(1)
            
            # Capture multiple frames for better quality
            best_frame = None
            best_confidence = 0
            
            for attempt in range(5):
                ret, frame = cap.read()
                if not ret:
                    continue
                    
                # Find face encodings
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                face_locations = face_recognition.face_locations(rgb_frame, model="hog")
                
                if len(face_locations) == 1:
                    # Calculate face area as confidence metric
                    top, right, bottom, left = face_locations[0]
                    face_area = (bottom - top) * (right - left)
                    
                    if face_area > best_confidence:
                        best_confidence = face_area
                        best_frame = rgb_frame
                        
                time.sleep(0.5)
            
            if best_frame is None:
                self.log_message("No clear face detected - retry setup", "WARNING")
                return
                
            # Process best frame
            face_locations = face_recognition.face_locations(best_frame)
            
            if len(face_locations) != 1:
                self.log_message("Face detection failed - ensure single face", "WARNING")
                return
                
            # Get face encoding
            face_encodings = face_recognition.face_encodings(best_frame, face_locations)
            if len(face_encodings) == 0:
                self.log_message("Face encoding failed", "ERROR")
                return
                
            self.authentic_face_encoding = face_encodings[0]
            
            # Validate encoding before saving
            if not isinstance(self.authentic_face_encoding, np.ndarray) or self.authentic_face_encoding.shape != (128,):
                self.log_message("Invalid face encoding generated", "ERROR")
                return
            
            # Save to file with backup
            face_file = "authentic_face.npy"
            backup_file = "authentic_face_backup.npy"
            
            # Create backup if file exists
            if os.path.exists(face_file):
                try:
                    os.rename(face_file, backup_file)
                except OSError:
                    pass
            
            # Save new encoding
            np.save(face_file, self.authentic_face_encoding)
            
            # Verify saved file
            try:
                test_load = np.load(face_file)
                if test_load.shape == (128,):
                    self.log_message("Face setup completed successfully", "SECURITY")
                    # Remove backup on success
                    if os.path.exists(backup_file):
                        os.remove(backup_file)
                else:
                    raise ValueError("Saved file corrupted")
            except Exception:
                self.log_message("Face save verification failed", "ERROR")
                # Restore backup if available
                if os.path.exists(backup_file):
                    os.rename(backup_file, face_file)
            
        except Exception as e:
            self.log_message(f"Face setup error: {str(e)[:50]}", "ERROR")
        finally:
            if cap is not None:
                cap.release()
            
    def initialize_aws(self):
        """Initialize AWS EC2 client with enhanced security"""
        try:
            # Validate region before initialization
            if not self.aws_config.get('region'):
                self.log_message("AWS region not configured", "SECURITY")
                return
            
            # Initialize with timeout and retry configuration
            import botocore.config
            config = botocore.config.Config(
                region_name=self.aws_config['region'],
                retries={'max_attempts': 3, 'mode': 'adaptive'},
                connect_timeout=10,
                read_timeout=10
            )
            
            self.ec2_client = boto3.client('ec2', config=config)
            self.ec2_resource = boto3.resource('ec2', config=config)
            
            # Test AWS credentials with limited scope
            try:
                response = self.ec2_client.describe_regions()
                self.log_message("AWS credentials verified", "AWS")
                self.log_message(f"Connected to region: {self.aws_config['region']}", "AWS")
            except ClientError as e:
                error_code = e.response['Error']['Code']
                if error_code == 'UnauthorizedOperation':
                    self.log_message("AWS: Insufficient permissions", "SECURITY")
                else:
                    self.log_message(f"AWS auth error: {error_code}", "SECURITY")
                    
        except NoCredentialsError:
            self.log_message("AWS credentials not found - check configuration", "SECURITY")
            self.ec2_client = None
            self.ec2_resource = None
        except Exception as e:
            self.log_message(f"AWS init error: {str(e)[:100]}", "ERROR")
            self.ec2_client = None
            self.ec2_resource = None
            
    def authenticate_face(self, frame):
        """Authenticate face against stored authentic face"""
        if self.authentic_face_encoding is None:
            return False
            
        try:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_frame)
            
            if len(face_locations) == 0:
                return False
            elif len(face_locations) > 1:
                self.log_message("Multiple faces detected", "ERROR")
                return False
                
            face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
            if len(face_encodings) == 0:
                return False
                
            # Compare with authentic face
            matches = face_recognition.compare_faces([self.authentic_face_encoding], face_encodings[0])
            return matches[0]
            
        except Exception as e:
            self.log_message(f"Face auth error: {str(e)}", "ERROR")
            return False
            
    def launch_ec2_instance(self, count=1):
        """Launch new EC2 instance(s)"""
        try:
            if not self.ec2_client:
                self.log_message("AWS not initialized", "ERROR")
                return
                
            self.log_message(f"Launching {count} instance(s)...", "ACTION")
            
            response = self.ec2_client.run_instances(
                ImageId=self.aws_config['ami_id'],
                InstanceType=self.aws_config['instance_type'],
                MinCount=count,
                MaxCount=count
            )
            
            instance_ids = [instance['InstanceId'] for instance in response['Instances']]
            
            if count == 1:
                self.log_message(f"Instance {instance_ids[0]} launched", "SUCCESS")
                self.update_last_action(f"Launched {instance_ids[0]}")
            else:
                self.log_message(f"{count} instances launched", "SUCCESS")
                self.update_last_action(f"Launched {count} instances")
                
        except ClientError as e:
            self.log_message(f"AWS Error: {e.response['Error']['Message']}", "ERROR")
        except Exception as e:
            self.log_message(f"Launch failed: {str(e)}", "ERROR")
            
    def terminate_one_instance(self):
        """Terminate one running EC2 instance"""
        try:
            if not self.ec2_client:
                self.log_message("AWS not initialized", "ERROR")
                return
                
            if not self.running_instances:
                self.log_message("No running instances", "ERROR")
                return
                
            # Terminate the first running instance
            instance_to_terminate = self.running_instances[0]
            self.log_message(f"Terminating {instance_to_terminate}", "ACTION")
            
            self.ec2_client.terminate_instances(InstanceIds=[instance_to_terminate])
            self.log_message(f"Instance terminated", "SUCCESS")
            self.update_last_action(f"Terminated {instance_to_terminate}")
            
        except ClientError as e:
            self.log_message(f"AWS Error: {e.response['Error']['Message']}", "ERROR")
        except Exception as e:
            self.log_message(f"Termination failed: {str(e)}", "ERROR")
            
    def terminate_all_instances(self):
        """Terminate all running EC2 instances"""
        try:
            if not self.ec2_client:
                self.log_message("AWS not initialized", "ERROR")
                return
                
            if not self.running_instances:
                self.log_message("No running instances", "ERROR")
                return
                
            instance_count = len(self.running_instances)
            self.log_message(f"Terminating {instance_count} instances", "ACTION")
            
            self.ec2_client.terminate_instances(InstanceIds=self.running_instances.copy())
            self.log_message(f"All instances terminated", "SUCCESS")
            self.update_last_action(f"Terminated {instance_count}")
            
        except ClientError as e:
            self.log_message(f"AWS Error: {e.response['Error']['Message']}", "ERROR")
        except Exception as e:
            self.log_message(f"Bulk termination failed: {str(e)}", "ERROR")
            
    def start_all_stopped_instances(self):
        """Start all stopped EC2 instances"""
        try:
            if not self.ec2_client:
                self.log_message("AWS not initialized", "ERROR")
                return
                
            if not self.stopped_instances:
                self.log_message("No stopped instances", "ERROR")
                return
                
            instance_count = len(self.stopped_instances)
            self.log_message(f"Starting {instance_count} instances", "ACTION")
            
            self.ec2_client.start_instances(InstanceIds=self.stopped_instances.copy())
            self.log_message(f"Instances started", "SUCCESS")
            self.update_last_action(f"Started {instance_count}")
            
        except ClientError as e:
            self.log_message(f"AWS Error: {e.response['Error']['Message']}", "ERROR")
        except Exception as e:
            self.log_message(f"Start failed: {str(e)}", "ERROR")
            
    def stop_all_running_instances(self):
        """Stop all running EC2 instances (without terminating)"""
        try:
            if not self.ec2_client:
                self.log_message("AWS not initialized", "ERROR")
                return
                
            if not self.running_instances:
                self.log_message("No running instances", "ERROR")
                return
                
            instance_count = len(self.running_instances)
            self.log_message(f"Stopping {instance_count} instances", "ACTION")
            
            self.ec2_client.stop_instances(InstanceIds=self.running_instances.copy())
            self.log_message(f"Instances stopped", "SUCCESS")
            self.update_last_action(f"Stopped {instance_count}")
            
        except ClientError as e:
            self.log_message(f"AWS Error: {e.response['Error']['Message']}", "ERROR")
        except Exception as e:
            self.log_message(f"Stop failed: {str(e)}", "ERROR")
            
    def pause_system(self):
        """Pause the system (ignore gestures)"""
        self.system_paused = True
        self.system_status.config(text="System: PAUSED", foreground="red")
        self.resume_button.config(state="normal")
        self.log_message("System paused", "ACTION")
        self.update_last_action("System paused")
        
    def resume_system(self):
        """Resume the system"""
        self.system_paused = False
        self.system_status.config(text="System: Active", foreground="green")
        self.resume_button.config(state="disabled")
        self.log_message("System resumed", "SUCCESS")
        self.update_last_action("System resumed")
        
    def detect_gesture_type(self, hand):
        """Detect specific gesture types"""
        lm_list = hand["lmList"]
        if not lm_list:
            return None
            
        fingers_up = self.hand_detector.fingersUp(hand)
        
        # All fingers up
        if fingers_up == [1, 1, 1, 1, 1]:
            return "all_fingers_up"
        
        # Thumbs up (only thumb up)
        elif fingers_up == [1, 0, 0, 0, 0]:
            return "thumbs_up"
        
        # Thumbs down (thumb down, others up - approximation)
        elif fingers_up == [0, 1, 1, 1, 1]:
            return "thumbs_down"
        
        # Victory sign (index and middle finger up)
        elif fingers_up == [0, 1, 1, 0, 0]:
            return "victory"
        
        # Closed fist (no fingers up)
        elif fingers_up == [0, 0, 0, 0, 0]:
            return "closed_fist"
            
        return None
        
    def process_hand_gestures(self, frame):
        """Process hand gestures and execute corresponding actions"""
        if self.system_paused:
            return
            
        try:
            hands, img = self.hand_detector.findHands(frame, draw=True)
            
            if not hands:
                return
                
            # Detect gestures for each hand
            left_gesture = None
            right_gesture = None
            
            for hand in hands:
                hand_type = hand["type"]  # "Left" or "Right"
                gesture = self.detect_gesture_type(hand)
                
                if hand_type == "Left":
                    left_gesture = gesture
                elif hand_type == "Right":
                    right_gesture = gesture
            
            # Process gesture combinations with enhanced logging
            if len(hands) == 2:  # Both hands detected
                if left_gesture == "all_fingers_up" and right_gesture == "all_fingers_up":
                    self.log_message("🚨 TERMINATE ALL - Both hands up", "GESTURE")
                    self.terminate_all_instances()
                    time.sleep(3)
                    
                elif left_gesture == "thumbs_up" and right_gesture == "thumbs_up":
                    self.log_message("👍 START ALL - Both thumbs up", "GESTURE")
                    self.start_all_stopped_instances()
                    time.sleep(3)
                    
                elif left_gesture == "thumbs_down" and right_gesture == "thumbs_down":
                    self.log_message("👎 STOP ALL - Both thumbs down", "GESTURE")
                    self.stop_all_running_instances()
                    time.sleep(3)
                    
                elif left_gesture == "victory" and right_gesture == "victory":
                    self.log_message("✌️ LAUNCH 2 - Both victory signs", "GESTURE")
                    self.launch_ec2_instance(count=2)
                    time.sleep(3)
                    
                elif left_gesture == "closed_fist" and right_gesture == "closed_fist":
                    self.log_message("✊ PAUSE - Both fists", "GESTURE")
                    self.pause_system()
                    time.sleep(3)
                    
            elif len(hands) == 1:  # Single hand detected
                hand = hands[0]
                hand_type = hand["type"]
                gesture = self.detect_gesture_type(hand)
                
                if gesture == "all_fingers_up":
                    if hand_type == "Right":
                        self.log_message("🚀 LAUNCH - Right hand up", "GESTURE")
                        self.launch_ec2_instance()
                        time.sleep(3)
                        
                    elif hand_type == "Left":
                        self.log_message("🗑️ TERMINATE - Left hand up", "GESTURE")
                        self.terminate_one_instance()
                        time.sleep(3)
                
        except Exception as e:
            self.log_message(f"Gesture error: {str(e)}", "ERROR")
            
    def update_instance_lists(self):
        """Update instance lists from AWS"""
        try:
            if not self.ec2_client:
                return
                
            response = self.ec2_client.describe_instances()
            
            running_instances = []
            stopped_instances = []
            
            for reservation in response['Reservations']:
                for instance in reservation['Instances']:
                    instance_id = instance['InstanceId']
                    state = instance['State']['Name']
                    
                    if state == 'running':
                        running_instances.append(instance_id)
                    elif state == 'stopped':
                        stopped_instances.append(instance_id)
                    elif state == 'stopping':
                        # Treat stopping instances as running for UI purposes
                        running_instances.append(instance_id)
                    elif state == 'starting':
                        # Treat starting instances as stopped for UI purposes
                        stopped_instances.append(instance_id)
                        
            self.running_instances = running_instances
            self.stopped_instances = stopped_instances
            
            # Update UI
            self.running_listbox.delete(0, tk.END)
            for instance in self.running_instances:
                self.running_listbox.insert(tk.END, instance)
                
            self.stopped_listbox.delete(0, tk.END)
            for instance in self.stopped_instances:
                self.stopped_listbox.insert(tk.END, instance)
                
            # Update stats
            self.stats_running.config(text=f"Active: {len(self.running_instances)}")
            self.stats_stopped.config(text=f"Stopped: {len(self.stopped_instances)}")
            
        except Exception as e:
            self.log_message(f"Instance update error: {str(e)}", "ERROR")
            
    def start_instance_monitoring(self):
        """Start monitoring instances in background"""
        def monitor():
            while True:
                if self.ec2_client and not self.system_paused:
                    self.update_instance_lists()
                time.sleep(10)  # Update every 10 seconds
                
        monitor_thread = threading.Thread(target=monitor)
        monitor_thread.daemon = True
        monitor_thread.start()
        
    def camera_loop(self):
        """Main camera processing loop"""
        try:
            self.camera = cv2.VideoCapture(0)
            if not self.camera.isOpened():
                self.log_message("Camera not found", "ERROR")
                return
                
            self.log_message("Camera started", "INFO")
            self.camera_status.config(text="Camera: ON", foreground="green")
            self.camera_feed_active = True
            
            face_auth_start_time = time.time()
            
            while self.running:
                ret, frame = self.camera.read()
                if not ret:
                    self.log_message("Failed to read from camera", "ERROR")
                    break
                    
                # Update camera feed in UI if enabled
                if self.show_camera_feed:
                    self.update_camera_feed(frame)
                    
                # Face authentication phase (first 5 seconds)
                if not self.face_authenticated:
                    elapsed_time = time.time() - face_auth_start_time
                    
                    if elapsed_time < 5:
                        self.log_message("Provide authentic face", "INFO")
                        
                        if self.authenticate_face(frame):
                            self.face_authenticated = True
                            self.auth_status.config(text="Authentication: Verified", foreground="green")
                            self.system_status.config(text="System: Active", foreground="green")
                            self.log_message("Face verified - hand detection", "SUCCESS")
                        
                    else:
                        self.log_message("Access Denied - Not authentic face", "ERROR")
                        self.stop_system()
                        break
                        
                # Hand gesture detection phase
                else:
                    self.process_hand_gestures(frame)
                    
                time.sleep(0.1)  # Small delay to prevent excessive processing
                
        except Exception as e:
            self.log_message(f"Camera loop error: {str(e)}", "ERROR")
        finally:
            self.camera_feed_active = False
            if self.camera:
                self.camera.release()
                self.camera = None
            if self.camera_label and not self.running:
                self.camera_label.configure(image="", text="Camera feed will appear here\nwhen system is active")
                
    def start_system(self):
        """Start the computer vision system"""
        if self.authentic_face_encoding is None:
            self.log_message("Please setup authentic face", "ERROR")
            return
            
        self.running = True
        self.face_authenticated = False
        self.system_paused = False
        self.show_camera_feed = True  # Enable camera feed by default when starting
        
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        self.resume_button.config(state="disabled")
        
        self.log_message("Initializing camera...", "INFO")
        
        # Start camera in separate thread
        self.camera_thread = threading.Thread(target=self.camera_loop)
        self.camera_thread.daemon = True
        self.camera_thread.start()
        
    def confirm_terminate_all(self):
        """Show confirmation dialog for terminating all instances"""
        result = messagebox.askyesno(
            "Terminate All Instances",
            "Are you sure you want to terminate ALL EC2 instances in all regions?",
            icon='warning'
        )
        return result
        
    def stop_system(self):
        """Stop the computer vision system with confirmation for terminating instances"""
        # Show confirmation dialog if there are running instances
        if self.running_instances:
            if self.confirm_terminate_all():
                self.log_message("Terminating all instances before stopping...", "ACTION")
                self.terminate_all_instances()
                time.sleep(2)  # Wait for termination
        
        self.running = False
        self.system_paused = False
        self.show_camera_feed = False
        
        if hasattr(self, 'camera_thread'):
            self.camera_thread.join(timeout=2)
            
        self.camera_status.config(text="Camera: OFF", foreground="red")
        self.auth_status.config(text="Authentication: Not Verified", foreground="red")
        self.system_status.config(text="System: Ready", foreground="blue")
        
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.resume_button.config(state="disabled")
        
        if self.camera_label:
            self.camera_label.configure(image="", text="Camera feed will appear here\nwhen system is active")
            
        self.log_message("System stopped", "INFO")
        
    def run(self):
        """Run the application"""
        self.log_message("AWS Computer Vision Controller started", "INFO")
        
        # Handle window closing with confirmation
        def on_closing():
            # Show confirmation dialog if there are running instances
            if self.running_instances:
                if self.confirm_terminate_all():
                    self.log_message("Terminating all instances before closing...", "ACTION")
                    self.terminate_all_instances()
                    time.sleep(2)  # Wait for termination
            
            self.stop_system()
            self.root.destroy()
            
        self.root.protocol("WM_DELETE_WINDOW", on_closing)
        self.root.mainloop()

if __name__ == "__main__":
    app = AWSComputerVisionApp()
    app.run()