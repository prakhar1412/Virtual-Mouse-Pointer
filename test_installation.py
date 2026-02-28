#!/usr/bin/env python3
"""
Test script to verify Virtual Mouse Pointer installation
This script checks if all dependencies are installed and webcam is working
"""

import sys
import importlib

def test_imports():
    """Test if all required packages can be imported"""
    print("Testing package imports...")
    
    packages = [
        ('cv2', 'OpenCV'),
        ('mediapipe', 'MediaPipe'),
        ('pyautogui', 'PyAutoGUI'),
        ('numpy', 'NumPy')
    ]
    
    all_good = True
    
    for package, name in packages:
        try:
            importlib.import_module(package)
            print(f"✓ {name} imported successfully")
        except ImportError as e:
            print(f"✗ {name} import failed: {e}")
            all_good = False
    
    return all_good

def test_webcam():
    """Test if webcam is accessible"""
    print("\nTesting webcam access...")
    
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            print("✗ Webcam not accessible")
            return False
        
        # Try to read a frame
        ret, frame = cap.read()
        cap.release()
        
        if ret:
            print("✓ Webcam is working")
            return True
        else:
            print("✗ Could not read frame from webcam")
            return False
            
    except Exception as e:
        print(f"✗ Webcam test failed: {e}")
        return False

def test_screen_access():
    """Test if we can access screen information"""
    print("\nTesting screen access...")
    
    try:
        import pyautogui
        width, height = pyautogui.size()
        print(f"✓ Screen detected: {width}x{height}")
        return True
    except Exception as e:
        print(f"✗ Screen access failed: {e}")
        return False

def main():
    """Run all tests"""
    print("=" * 50)
    print("Virtual Mouse Pointer - Installation Test")
    print("=" * 50)
    
    # Test imports
    imports_ok = test_imports()
    
    # Test webcam
    webcam_ok = test_webcam()
    
    # Test screen access
    screen_ok = test_screen_access()
    
    print("\n" + "=" * 50)
    print("Test Results:")
    print("=" * 50)
    
    if imports_ok and webcam_ok and screen_ok:
        print("🎉 All tests passed! Your system is ready to run Virtual Mouse Pointer.")
        print("\nTo start the application:")
        print("1. Run: python virtual_mouse.py")
        print("2. Or double-click: run.bat (Windows) / run.sh (Linux/macOS)")
    else:
        print("❌ Some tests failed. Please check the issues above.")
        
        if not imports_ok:
            print("\nTo fix import issues:")
            print("1. Make sure you're in the virtual environment")
            print("2. Run: pip install -r requirements.txt")
        
        if not webcam_ok:
            print("\nTo fix webcam issues:")
            print("1. Check if your webcam is connected")
            print("2. Make sure no other application is using the webcam")
            print("3. Try changing the camera index in virtual_mouse.py")
    
    print("\nPress Enter to exit...")
    input()

if __name__ == "__main__":
    main()
