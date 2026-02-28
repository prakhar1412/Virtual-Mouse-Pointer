import cv2
import pyautogui
import numpy as np
import time
from collections import deque

class SimpleVirtualMouse:
    def __init__(self):
        # Initialize webcam
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        # Get screen dimensions
        self.screen_width, self.screen_height = pyautogui.size()
        
        # Smoothing buffer for cursor movement
        self.cursor_buffer = deque(maxlen=5)
        
        # Gesture detection parameters
        self.click_threshold = 50  # Distance threshold for click detection
        self.scroll_threshold = 80  # Distance threshold for scroll detection
        
        # State tracking
        self.left_click_pressed = False
        self.right_click_pressed = False
        
        # Disable pyautogui failsafe (ESC key will be handled manually)
        pyautogui.FAILSAFE = False
        
        # Color ranges for hand detection (HSV)
        self.lower_skin = np.array([0, 20, 70], dtype=np.uint8)
        self.upper_skin = np.array([20, 255, 255], dtype=np.uint8)
        
        print("Simple Virtual Mouse Pointer initialized!")
        print("Controls:")
        print("- Move hand: Move cursor")
        print("- Close fist: Left click")
        print("- Two fingers: Right click")
        print("- Three fingers: Scroll")
        print("- ESC key: Quit")
    
    def detect_hand(self, frame):
        """Detect hand using color-based segmentation"""
        # Convert to HSV color space
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # Create mask for skin color
        mask = cv2.inRange(hsv, self.lower_skin, self.upper_skin)
        
        # Apply morphological operations to clean up the mask
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        
        # Find contours
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if contours:
            # Get the largest contour (assumed to be the hand)
            largest_contour = max(contours, key=cv2.contourArea)
            
            # Get bounding rectangle
            x, y, w, h = cv2.boundingRect(largest_contour)
            
            # Calculate center of hand
            center_x = x + w // 2
            center_y = y + h // 2
            
            # Calculate area for gesture detection
            area = cv2.contourArea(largest_contour)
            
            return (center_x, center_y), area, largest_contour
        
        return None, 0, None
    
    def detect_gestures(self, center, area, contour):
        """Detect gestures based on hand area and shape"""
        if center is None:
            return
        
        x, y = center
        
        # Map hand center to screen coordinates
        screen_x = int(np.interp(x, [0, 640], [0, self.screen_width]))
        screen_y = int(np.interp(y, [0, 480], [0, self.screen_height]))
        
        # Apply smoothing
        smooth_x, smooth_y = self.smooth_cursor_position(screen_x, screen_y)
        
        # Move cursor
        pyautogui.moveTo(smooth_x, smooth_y)
        
        # Gesture detection based on contour area and shape
        if contour is not None:
            # Calculate convex hull and defects
            hull = cv2.convexHull(contour, returnPoints=False)
            defects = cv2.convexityDefects(contour, hull)
            
            if defects is not None:
                # Count fingers based on convexity defects
                finger_count = 0
                for i in range(defects.shape[0]):
                    s, e, f, d = defects[i, 0]
                    if d > 1000:  # Filter out small defects
                        finger_count += 1
                
                # Gesture recognition
                if finger_count == 0 and area > 15000:  # Closed fist
                    if not self.left_click_pressed:
                        pyautogui.click(button='left')
                        self.left_click_pressed = True
                        print("Left click performed")
                    self.right_click_pressed = False
                elif finger_count == 1:  # Two fingers slightly spread
                    self.left_click_pressed = False
                    if not self.right_click_pressed:
                        pyautogui.click(button='right')
                        self.right_click_pressed = True
                        print("Right click performed")
                elif finger_count == 2:  # Three+ fingers (scroll gesture)
                    self.left_click_pressed = False
                    self.right_click_pressed = False
                    # Scroll based on vertical position
                    scroll_amount = int((y - 240) / 10)  # Center at 240
                    if abs(scroll_amount) > 5:
                        pyautogui.scroll(-scroll_amount)
                        print(f"Scroll: {scroll_amount}")
                else:
                    self.left_click_pressed = False
                    self.right_click_pressed = False
    
    def smooth_cursor_position(self, x, y):
        """Apply smoothing to cursor position to reduce jitter"""
        self.cursor_buffer.append((x, y))
        
        if len(self.cursor_buffer) < 3:
            return x, y
        
        # Calculate weighted average of recent positions
        weights = np.linspace(0.1, 1.0, len(self.cursor_buffer))
        weights = weights / np.sum(weights)
        
        smooth_x = sum(pos[0] * weight for pos, weight in zip(self.cursor_buffer, weights))
        smooth_y = sum(pos[1] * weight for pos, weight in zip(self.cursor_buffer, weights))
        
        return int(smooth_x), int(smooth_y)
    
    def run(self):
        """Main loop for the virtual mouse"""
        print("Starting Simple Virtual Mouse Pointer...")
        print("Press ESC to quit")
        
        while True:
            ret, frame = self.cap.read()
            if not ret:
                print("Failed to grab frame")
                break
            
            # Flip the frame horizontally for a later selfie-view display
            frame = cv2.flip(frame, 1)
            
            # Detect hand
            center, area, contour = self.detect_hand(frame)
            
            # Draw hand detection
            if center is not None:
                x, y = center
                cv2.circle(frame, (x, y), 10, (0, 255, 0), -1)
                cv2.putText(frame, f"Hand: ({x}, {y})", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                
                # Draw contour
                if contour is not None:
                    cv2.drawContours(frame, [contour], -1, (255, 0, 0), 2)
                
                # Detect gestures
                self.detect_gestures(center, area, contour)
            
            # Add instructions to the frame
            cv2.putText(frame, "Move hand: Move cursor", (10, 60), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(frame, "Close fist: Left click", (10, 90), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(frame, "One finger: Right click", (10, 120), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(frame, "Two fingers: Scroll", (10, 150), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(frame, "Press ESC to quit", (10, 180), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            
            # Display the frame
            cv2.imshow('Simple Virtual Mouse Pointer', frame)
            
            # Check for ESC key to quit
            key = cv2.waitKey(1) & 0xFF
            if key == 27:  # ESC key
                break
        
        # Clean up
        self.cleanup()
    
    def cleanup(self):
        """Clean up resources"""
        print("Cleaning up...")
        self.cap.release()
        cv2.destroyAllWindows()

def main():
    """Main function to run the simple virtual mouse"""
    try:
        virtual_mouse = SimpleVirtualMouse()
        virtual_mouse.run()
    except KeyboardInterrupt:
        print("\nProgram interrupted by user")
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        print("Simple Virtual Mouse Pointer stopped")

if __name__ == "__main__":
    main()
