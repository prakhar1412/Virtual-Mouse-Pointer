import cv2
import mediapipe as mp
import pyautogui
import numpy as np
import time
import math

class VirtualMouse:
    def __init__(self):
        # Initialize MediaPipe Hands
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        self.mp_drawing = mp.solutions.drawing_utils
        
        # Initialize webcam
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        # Screen dimensions
        self.screen_width, self.screen_height = pyautogui.size()
        
        # Interaction Area (Frame Reduction) 
        # Defines the padding from the frame edges where movement is mapped
        self.frame_reduction = 100 
        
        # State variables
        self.prev_x, self.prev_y = 0, 0
        self.curr_x, self.curr_y = 0, 0
        
        # Smoothing
        self.smoothening = 5  # Higher = smoother but more lag
        
        # Click/Drag State
        self.is_dragging = False
        self.drag_start_time = 0
        self.pinch_start_time = 0
        self.is_pinched = False
        
        # Scroll State
        self.scroll_prev_y = 0
        
        # Right-click cooldown tracker
        self.last_right_click = 0
        
        # Disable pyautogui failsafe
        pyautogui.FAILSAFE = False
        
        # FPS calculation
        self.p_time = 0
        
        print("Virtual Mouse Pointer Advanced Initialized!")

    def find_hands(self, img, draw=True):
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        self.results = self.hands.process(img_rgb)
        
        if self.results.multi_hand_landmarks:
            for hand_lms in self.results.multi_hand_landmarks:
                if draw:
                    self.mp_drawing.draw_landmarks(
                        img, hand_lms, self.mp_hands.HAND_CONNECTIONS)
        return img

    def get_position(self, img, hand_no=0):
        lm_list = []
        if self.results.multi_hand_landmarks:
            my_hand = self.results.multi_hand_landmarks[hand_no]
            for id, lm in enumerate(my_hand.landmark):
                h, w, c = img.shape
                cx, cy = int(lm.x * w), int(lm.y * h)
                lm_list.append([id, cx, cy])
        return lm_list

    def fingers_up(self, lm_list):
        fingers = []
        # Thumb (check if tip is to the left/right of ip based on hand side)
        # Assuming right hand for simplicity usually, but let's use x-coord comparison logic
        # For simplicity in this reliable version: Check if tipx < ipx (Right Hand)
        # We will use a simpler vertical check for other fingers, and a relative check for thumb
        
        # Thumb
        if lm_list[4][1] < lm_list[3][1]: # Assuming right hand facing camera
             fingers.append(1)
        else:
             fingers.append(0)
             
        # 4 Fingers
        for id in range(8, 21, 4):
            if lm_list[id][2] < lm_list[id - 2][2]: # Tip y < Pip y (screen is inverted y)
                fingers.append(1)
            else:
                fingers.append(0)
        return fingers

    def calculate_distance(self, p1, p2, img=None):
        x1, y1 = p1[1], p1[2]
        x2, y2 = p2[1], p2[2]
        length = math.hypot(x2 - x1, y2 - y1)
        return length, img, [x1, y1, x2, y2, (x1+x2)//2, (y1+y2)//2]

    def run(self):
        print("Controls:")
        print(" - Move Cursor: Index Finger Up")
        print(" - Left Click: Pinch (Index + Thumb) quick release")
        print(" - Drag: Pinch (Index + Thumb) and hold")
        print(" - Right Click: Index + Middle Fingers Up (Spread)") # Changed for reliability or use Pinch Middle?
        print("   -> Alternative Right Click: Pinch Middle + Thumb") 
        print(" - Scroll: Index + Middle Up (Together)")
        
        try:
            while True:
                success, img = self.cap.read()
                if not success:
                    break
                
                # 1. Find Hands
                img = cv2.flip(img, 1) # Mirror for natural interaction
                img = self.find_hands(img)
                lm_list = self.get_position(img)
                
                # Draw Active Area
                h, w, c = img.shape
                cv2.rectangle(img, (self.frame_reduction, self.frame_reduction), 
                             (w - self.frame_reduction, h - self.frame_reduction),
                             (255, 0, 255), 2)
                
                if len(lm_list) != 0:
                    x1, y1 = lm_list[8][1:] # Index Tip
                    x2, y2 = lm_list[12][1:] # Middle Tip
                    
                    # 2. Check which fingers are up
                    fingers = self.fingers_up(lm_list)
                    # fingers: [Thumb, Index, Middle, Ring, Pinky]
                    
                    # 3. Mode Selection

                    # Calculate Pinch Distance (Index + Thumb) for Click Stability check
                    length, img, line_info = self.calculate_distance(lm_list[8], lm_list[4], img)

                    # --- Moving Mode: Only Index Finger is Up ---
                    if fingers[1] == 1 and fingers[2] == 0:
                        # Convert Coordinates
                        x3 = np.interp(x1, (self.frame_reduction, w - self.frame_reduction), (0, self.screen_width))
                        y3 = np.interp(y1, (self.frame_reduction, h - self.frame_reduction), (0, self.screen_height))
                        
                        # Optimization: Click Stabilization
                        # If fingers are getting close to pinching (length < 60), FREEZE cursor.
                        # This prevents the cursor from jittering away when you perform the click action.
                        if length > 60:
                            # Smooth Values
                            self.curr_x = self.prev_x + (x3 - self.prev_x) / self.smoothening
                            self.curr_y = self.prev_y + (y3 - self.prev_y) / self.smoothening
                            
                            # Move Mouse
                            pyautogui.moveTo(self.curr_x, self.curr_y)
                            self.prev_x, self.prev_y = self.curr_x, self.curr_y
                        else:
                            # Visual indicator that cursor is locked for clicking
                            cv2.circle(img, (x1, y1), 15, (0, 255, 255), cv2.FILLED) # Yellow = Locked

                        cv2.circle(img, (x1, y1), 10, (255, 0, 255), cv2.FILLED)
                        
                        # Reset Drag if we were dragging
                        if self.is_dragging:
                            pyautogui.mouseUp()
                            self.is_dragging = False
                            print("Drag Released")

                    # --- Clicking / Dragging Mode: Index and Thumb are close ---
                    # Uses the 'length' calculated above
                    
                    if length < 40: # Threshold for pinch
                        cv2.circle(img, (line_info[4], line_info[5]), 15, (0, 255, 0), cv2.FILLED)
                        
                        if not self.is_pinched:
                            self.is_pinched = True
                            self.pinch_start_time = time.time()
                        
                        # Check for drag
                        # Optimization: Reduced drag hold time to 0.3s for snappier feel
                        if self.is_pinched and (time.time() - self.pinch_start_time > 0.3):
                            if not self.is_dragging:
                                pyautogui.mouseDown()
                                self.is_dragging = True
                                print("Dragging Started")
                            
                            # Allow movement WHILE dragging (override the freeze)
                            # We need to recalculate coords since we might be in this block without being in "Moving Mode" block
                            x3 = np.interp(x1, (self.frame_reduction, w - self.frame_reduction), (0, self.screen_width))
                            y3 = np.interp(y1, (self.frame_reduction, h - self.frame_reduction), (0, self.screen_height))
                            self.curr_x = self.prev_x + (x3 - self.prev_x) / self.smoothening
                            self.curr_y = self.prev_y + (y3 - self.prev_y) / self.smoothening
                            pyautogui.moveTo(self.curr_x, self.curr_y)
                            self.prev_x, self.prev_y = self.curr_x, self.curr_y

                    else:
                        # Released pinch
                        if self.is_pinched:
                            self.is_pinched = False
                            if self.is_dragging:
                                pyautogui.mouseUp()
                                self.is_dragging = False
                                print("Drag Released")
                            elif (time.time() - self.pinch_start_time < 0.3):
                                pyautogui.click()
                                print("Left Click")

                    # --- Right Click Mode: Middle + Thumb pinch ---
                    # Only active when NOT in pure moving mode (index only up)
                    # This prevents phantom right-clicks while moving the cursor.
                    if not (fingers[1] == 1 and fingers[2] == 0):
                        length_right, img, line_info_right = self.calculate_distance(lm_list[12], lm_list[4], img)
                        if length_right < 40:
                            if time.time() - self.last_right_click > 0.5:  # 0.5s cooldown
                                cv2.circle(img, (line_info_right[4], line_info_right[5]), 15, (0, 0, 255), cv2.FILLED)
                                pyautogui.rightClick()
                                self.last_right_click = time.time()
                                print("Right Click")

                    # --- Scroll Mode: Index and Middle are Up and Close ---
                    if fingers[1] == 1 and fingers[2] == 1:
                        # Check distance between fingers
                        length_fingers, img, _ = self.calculate_distance(lm_list[8], lm_list[12], img)
                        
                        if length_fingers < 50: # Fingers together
                            # Tracking Y movement
                            # We use the midpoint of the two fingers
                            current_scroll_y = (lm_list[8][2] + lm_list[12][2]) / 2
                            
                            if self.scroll_prev_y != 0:
                                diff = current_scroll_y - self.scroll_prev_y
                                if abs(diff) > 5: # Threshold
                                    # Optimization: Increased sensitivity (multiply by 3)
                                    scroll_amount = int(-diff * 3) 
                                    pyautogui.scroll(scroll_amount)
                                    ## print(f"Scrolling: {scroll_amount}")
                            
                            self.scroll_prev_y = current_scroll_y
                        else:
                            self.scroll_prev_y = 0 # Reset if fingers spread
                    else:
                        self.scroll_prev_y = 0


                # 4. Frame Rate
                c_time = time.time()
                fps = 1 / (c_time - self.p_time) if (c_time - self.p_time) > 0 else 0
                self.p_time = c_time
                cv2.putText(img, f'FPS: {int(fps)}', (20, 50), cv2.FONT_HERSHEY_PLAIN, 3, (255, 0, 0), 3)
                
                # Display
                cv2.imshow("Virtual Mouse Advanced", img)
                if cv2.waitKey(1) & 0xFF == 27: # ESC
                    break
        
        except Exception as e:
            print(f"Error: {e}")
        finally:
            self.cap.release()
            cv2.destroyAllWindows()

if __name__ == "__main__":
    vm = VirtualMouse()
    vm.run()
