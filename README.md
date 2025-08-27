# AWS Computer Vision Controller

A computer vision application that uses face authentication and hand gesture recognition to control AWS EC2 instances.

## Features

- **Face Authentication**: Secure access using face recognition
- **Hand Gesture Controls**: Control AWS EC2 instances with hand gestures
- **Real-time Logging**: Color-coded log queue showing all system activities
- **AWS Integration**: Direct integration with AWS EC2 services
- **Cross-Platform Support**: Windows, Linux, macOS, and Docker

## Hand Gesture Controls

| Gesture | Action |
|---------|--------|
| Right Hand ✋ | Launch new EC2 instance |
| Left Hand 🤚 | Terminate one EC2 instance |
| Both Hands ✋🤚 | Terminate ALL EC2 instances |
| Both Thumbs Up 👍👍 | Start all stopped instances |
| Both Thumbs Down 👎👎 | Stop all running instances |
| Both Victory ✌✌ | Launch 2 new instances |
| Both Fists ✊✊ | Pause system |

## Prerequisites

1. **Python 3.8+**
2. **Webcam/Camera** - Required for face authentication and hand gesture detection
3. **AWS Account** - With EC2 permissions
4. **AWS Credentials** - Configured on your system

## Installation

### Windows

1. **Run the setup script:**
   ```cmd
   setup_windows.bat
   ```

2. **Or manually install dependencies:**
   ```cmd
   pip install -r requirements.txt
   pip install dlib
   pip install face-recognition
   ```

### Linux/macOS

1. **Run the setup script:**
   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```

2. **Or manually install dependencies:**
   ```bash
   # On Ubuntu/Debian
   sudo apt-get update
   sudo apt-get install -y build-essential cmake pkg-config
   
   # On macOS (requires Homebrew)
   brew install cmake pkg-config
   
   # Python dependencies
   pip3 install -r requirements.txt
   pip3 install dlib
   pip3 install face-recognition
   ```

### Docker

1. **Build the Docker image:**
   ```bash
   docker build -t aws-computer-vision .
   ```

2. **Run the container:**
   ```bash
   docker run -it --device=/dev/video0 aws-computer-vision
   ```

## AWS Configuration

1. **Configure AWS credentials** (choose one method):
   
   **Method 1: AWS CLI**
   ```bash
   aws configure
   ```
   
   **Method 2: Environment Variables**
   ```bash
   # Windows
   set AWS_ACCESS_KEY_ID=your_access_key
   set AWS_SECRET_ACCESS_KEY=your_secret_key
   set AWS_DEFAULT_REGION=ap-south-1
   
   # Linux/macOS
   export AWS_ACCESS_KEY_ID=your_access_key
   export AWS_SECRET_ACCESS_KEY=your_secret_key
   export AWS_DEFAULT_REGION=ap-south-1
   ```
   
   **Method 3: AWS Credentials File**
   Create `~/.aws/credentials`:
   ```
   [default]
   aws_access_key_id = your_access_key
   aws_secret_access_key = your_secret_key
   region = ap-south-1
   ```

## Usage

### Windows

```cmd
run_windows.bat
```

Or directly:
```cmd
python app.py
```

### Linux/macOS

```bash
python3 app.py
```

### Docker

```bash
docker run -it --device=/dev/video0 aws-computer-vision
```

## Application Workflow

```
1. Setup Authentic Face (one-time setup)
2. Start System → Camera ON (5 seconds) → Face Authentication
3. If Face Verified → Hand Gesture Detection
4. If Face Not Verified → Access Denied
5. Hand Gestures → AWS EC2 Actions
6. All Actions → Color-coded Logs in UI Queue
```

## UI Features

### Main Dashboard
- **System Status Panel**: Camera, authentication, and system status
- **Camera Feed**: Real-time camera display with adjustable size
- **Instance Dashboard**: Running/stopped instances with statistics
- **Gesture Controls Reference**: Quick reference for all gestures
- **AWS Configuration**: Region and instance type selection

### Enhanced Color-Coded Logging (10 Levels)
- **INFO** (Blue): General information
- **SUCCESS** (Green): Successful operations
- **ERROR** (Red): Error messages
- **ACTION** (Orange): AWS actions in progress
- **WARNING** (Yellow): Warning messages
- **DEBUG** (Purple): Debug information
- **SECURITY** (Pink): Security-related events
- **AWS** (AWS Orange): AWS-specific operations
- **CAMERA** (Teal): Camera-related events
- **GESTURE** (Cyan): Gesture recognition with emojis (🚀🗑️👍👎✌️✊🚨)

### Safety Features
- Confirmation dialog when stopping system or closing application
- Warning prompt for terminating all instances
- Proper cleanup of resources on exit

## Configuration

The application is configured for:
- **Default AWS Region**: `ap-south-1` (Asia Pacific - Mumbai)
- **Default Instance Type**: `t2.micro`
- **Default AMI**: `ami-0d0ad8bb301edb745` (Amazon Linux 2)

To modify these settings, use the AWS Configuration panel in the UI or edit the corresponding values in [`app.py`](app.py):
- Line 37: `region`: 'ap-south-1'
- Line 38: `instance_type`: 't2.micro'
- Line 39: `ami_id`: 'ami-0d0ad8bb301edb745'

## Troubleshooting

### Common Issues

1. **"Camera not found"**
   - Ensure your webcam is connected and not being used by another application
   - Try changing the camera index in `cv2.VideoCapture(0)` to `cv2.VideoCapture(1)`

2. **"AWS credentials not found"**
   - Verify AWS credentials are properly configured
   - Check AWS CLI with: `aws sts get-caller-identity`

3. **"Face recognition module not loaded"**
   - Install dlib: `pip install dlib`
   - On Windows, you may need Visual Studio Build Tools

4. **"Multiple faces detected"**
   - Ensure only one person is visible to the camera during authentication

### Dependencies Issues

If you encounter issues with face_recognition or dlib installation:

**Windows:**
```cmd
pip install cmake
pip install dlib
pip install face_recognition
```

**macOS:**
```bash
brew install cmake
pip3 install dlib
pip3 install face_recognition
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get install cmake build-essential
sudo apt-get install libopenblas-dev liblapack-dev
pip3 install dlib
pip3 install face_recognition
```

## Security Notes

- Face encodings are stored locally in `authentic_face.npy`
- AWS credentials should be properly secured
- The application requires camera permissions
- Ensure your AWS account has appropriate EC2 permissions and billing alerts

## File Structure

```
├── app.py              # Main application file
├── requirements.txt    # Python dependencies
├── Dockerfile         # Docker configuration
├── setup_windows.bat  # Windows setup script
├── setup.sh          # Linux/macOS setup script
├── run_windows.bat   # Windows run script
├── README.md         # This file
└── authentic_face.npy # Face encoding (created after setup)
```

## AWS Permissions Required

Your AWS user/role needs the following EC2 permissions:
- `ec2:RunInstances`
- `ec2:TerminateInstances`
- `ec2:StartInstances`
- `ec2:StopInstances`
- `ec2:DescribeInstances`
- `ec2:DescribeRegions`

## Recent Improvements

### ✨ Enhanced System Logging
- **10 distinct color-coded log levels** (upgraded from 4 basic colors)
- **Emoji indicators** for gesture recognition actions
- **Better message visibility** for easier user distinction
- **Input validation and sanitization** for security

### 🔒 Security Enhancements
- **Comprehensive input validation** across all components
- **AWS configuration validation** with strict checking
- **Face encoding security** with file validation
- **Thread-safe operations** and proper resource cleanup
- **Zero security vulnerabilities** detected in security scan

### 🐛 Bug Fixes & Performance
- **Memory leak fixes** in log management
- **Race condition elimination** in camera handling
- **Enhanced error handling** throughout the application
- **Improved resource management** for better stability

## Cost Warning

⚠️ **Important**: This application can launch and terminate AWS EC2 instances, which may incur charges. Monitor your AWS billing and set up billing alerts to avoid unexpected costs.

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Verify all prerequisites are met
3. Check the system logs in the application UI
4. Ensure proper AWS permissions and credentials