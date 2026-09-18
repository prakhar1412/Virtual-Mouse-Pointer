import cv2
import mediapipe as mp
import pyautogui
import numpy as np
import time
import math
import argparse

class VirtualMouse:
    def __init__(
        self,
        camera_index=0,
        frame_reduction=100,
        smoothening=5,
        preview_width=480,
        preview_height=360,
    ):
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
        self.cap = cv2.VideoCapture(camera_index)
        if not self.cap.isOpened():
            raise RuntimeError(
                f"Could not open camera {camera_index}. "
                "Check that it is connected or try --camera 1."
            )
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        # Screen dimensions
        self.screen_width, self.screen_height = pyautogui.size()
        
        # Interaction Area (Frame Reduction) 
        # Defines the padding from the frame edges where movement is mapped
        self.frame_reduction = frame_reduction
        
        # State variables
        self.prev_x, self.prev_y = 0, 0
        self.curr_x, self.curr_y = 0, 0
        
        # Smoothing
        self.smoothening = smoothening  # Higher = smoother but more lag
        
        # Click/Drag State
        self.is_dragging = False
        self.drag_start_time = 0
        self.pinch_start_time = 0
        self.is_pinched = False
        
        # Scroll State
        self.scroll_prev_y = 0
        
        # Right-click cooldown tracker
        self.last_right_click = 0
        self.hand_side = "Right"

        # Disable pyautogui failsafe
        pyautogui.FAILSAFE = False
        
        # FPS calculation
        self.p_time = 0
        self.status = "No hand detected"
        self.preview_width = preview_width
        self.preview_height = preview_height
        self.window_name = "Virtual Mouse | ESC to quit"
        
        print(f"Virtual Mouse Pointer initialized (camera {camera_index})")

    def find_hands(self, img, draw=True):
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        self.results = self.hands.process(img_rgb)
        self.hand_side = "Right"

        if self.results.multi_handedness:
            for hand in self.results.multi_handedness:
                self.hand_side = hand.classification[0].label
                break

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

    def fingers_up(self, lm_list, hand_side="Right"):
        fingers = []

        # Thumb detection uses the detected hand side so the logic works for both left and right hands.
        if hand_side == "Left":
            thumb_open = lm_list[4][1] > lm_list[3][1]
        else:
            thumb_open = lm_list[4][1] < lm_list[3][1]
        fingers.append(1 if thumb_open else 0)

        # 4 Fingers
        for id in range(8, 21, 4):
            if lm_list[id][2] < lm_list[id - 2][2]:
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
            try:
                cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
            except cv2.error as error:
                raise RuntimeError(
                    "OpenCV was installed without window support. "
                    "Install opencv-python and remove opencv-python-headless."
                ) from error
            cv2.resizeWindow(self.window_name, self.preview_width, self.preview_height)
            try:
                cv2.setWindowProperty(self.window_name, cv2.WND_PROP_TOPMOST, 1)
            except cv2.error:
                pass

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
                    self.status = "Tracking"
                    x1, y1 = lm_list[8][1:] # Index Tip
                    x2, y2 = lm_list[12][1:] # Middle Tip
                    
                    # 2. Check which fingers are up
                    hand_side = self.hand_side if self.hand_side in ("Left", "Right") else "Right"
                    fingers = self.fingers_up(lm_list, hand_side)
                    # fingers: [Thumb, Index, Middle, Ring, Pinky]

                    # 3. Mode Selection
                    index_thumb_distance, img, line_info = self.calculate_distance(lm_list[8], lm_list[4], img)
                    middle_thumb_distance, img, line_info_right = self.calculate_distance(lm_list[12], lm_list[4], img)

                    # --- Moving Mode: Only Index Finger is Up ---
                    if fingers[1] == 1 and fingers[2] == 0 and fingers[3] == 0 and fingers[4] == 0:
                        self.status = "Moving"
                        x3 = np.interp(x1, (self.frame_reduction, w - self.frame_reduction), (0, self.screen_width))
                        y3 = np.interp(y1, (self.frame_reduction, h - self.frame_reduction), (0, self.screen_height))

                        if index_thumb_distance > 60:
                            self.curr_x = self.prev_x + (x3 - self.prev_x) / self.smoothening
                            self.curr_y = self.prev_y + (y3 - self.prev_y) / self.smoothening
                            pyautogui.moveTo(self.curr_x, self.curr_y)
                            self.prev_x, self.prev_y = self.curr_x, self.curr_y
                        else:
                            cv2.circle(img, (x1, y1), 15, (0, 255, 255), cv2.FILLED)

                        cv2.circle(img, (x1, y1), 10, (255, 0, 255), cv2.FILLED)

                        if self.is_dragging:
                            pyautogui.mouseUp()
                            self.is_dragging = False
                            print("Drag Released")

                    # --- Clicking / Dragging Mode: Index and Thumb are close ---
                    if fingers[1] == 1 and fingers[0] == 1 and index_thumb_distance < 40:
                        self.status = "Pinching" if not self.is_dragging else "Dragging"
                        cv2.circle(img, (line_info[4], line_info[5]), 15, (0, 255, 0), cv2.FILLED)

                        if not self.is_pinched:
                            self.is_pinched = True
                            self.pinch_start_time = time.time()

                        if self.is_pinched and (time.time() - self.pinch_start_time > 0.3):
                            if not self.is_dragging:
                                pyautogui.mouseDown()
                                self.is_dragging = True
                                print("Dragging Started")

                            x3 = np.interp(x1, (self.frame_reduction, w - self.frame_reduction), (0, self.screen_width))
                            y3 = np.interp(y1, (self.frame_reduction, h - self.frame_reduction), (0, self.screen_height))
                            self.curr_x = self.prev_x + (x3 - self.prev_x) / self.smoothening
                            self.curr_y = self.prev_y + (y3 - self.prev_y) / self.smoothening
                            pyautogui.moveTo(self.curr_x, self.curr_y)
                            self.prev_x, self.prev_y = self.curr_x, self.curr_y
                    else:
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
                    if fingers[0] == 1 and fingers[2] == 1 and fingers[1] == 0 and middle_thumb_distance < 40:
                        if time.time() - self.last_right_click > 0.5:
                            self.status = "Right Click"
                            cv2.circle(img, (line_info_right[4], line_info_right[5]), 15, (0, 0, 255), cv2.FILLED)
                            pyautogui.rightClick()
                            self.last_right_click = time.time()
                            print("Right Click")

                    # --- Scroll Mode: Index and Middle are Up and Close ---
                    if fingers[1] == 1 and fingers[2] == 1 and fingers[3] == 0 and fingers[4] == 0:
                        length_fingers, img, _ = self.calculate_distance(lm_list[8], lm_list[12], img)

                        if length_fingers < 50:
                            self.status = "Scrolling"
                            current_scroll_y = (lm_list[8][2] + lm_list[12][2]) / 2

                            if self.scroll_prev_y != 0:
                                diff = current_scroll_y - self.scroll_prev_y
                                if abs(diff) > 5:
                                    scroll_amount = int(-diff * 3)
                                    pyautogui.scroll(scroll_amount)

                            self.scroll_prev_y = current_scroll_y
                        else:
                            self.scroll_prev_y = 0
                    else:
                        self.scroll_prev_y = 0


                # 4. Frame Rate
                c_time = time.time()
                fps = 1 / (c_time - self.p_time) if (c_time - self.p_time) > 0 else 0
                self.p_time = c_time

                def add_tag(text, x, y, font_scale=0.55, text_color=(255, 255, 255), bg_color=(0, 0, 0), thickness=1):
                    (text_w, text_h), base_line = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness)
                    pad_x, pad_y = 10, 6
                    x1, y1 = x, y - text_h - pad_y
                    x2, y2 = x + text_w + pad_x * 2, y + pad_y
                    cv2.rectangle(img, (x1, y1), (x2, y2), bg_color, -1)
                    cv2.rectangle(img, (x1, y1), (x2, y2), (255, 255, 255), 1)
                    cv2.putText(img, text, (x + pad_x, y), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 0), thickness + 2, cv2.LINE_AA)
                    cv2.putText(img, text, (x + pad_x, y), cv2.FONT_HERSHEY_SIMPLEX, font_scale, text_color, thickness, cv2.LINE_AA)

                add_tag(f'FPS: {int(fps)}', 20, 35, 0.62, (0, 255, 255), (30, 30, 30), 2)
                add_tag(f'Status: {self.status}', 20, 68, 0.62, (255, 255, 255), (30, 30, 30), 2)

                # Corner-based gesture guide with stronger contrast for readability
                add_tag('Move: index only', 20, 110, 0.58, (255, 255, 255), (25, 25, 25), 1)
                add_tag('Left: index+thumb', max(20, w - 220), 35, 0.58, (0, 255, 127), (25, 25, 25), 1)
                add_tag('Right: mid+thumb', 20, h - 18, 0.58, (255, 170, 70), (25, 25, 25), 1)
                add_tag('Scroll: index+mid', max(20, w - 220), h - 18, 0.58, (255, 255, 255), (25, 25, 25), 1)
                add_tag('ESC = quit', w // 2 - 70, h - 18, 0.58, (255, 0, 0), (25, 25, 25), 1)

                # Display
                cv2.imshow(self.window_name, img)
                if cv2.waitKey(1) & 0xFF == 27: # ESC
                    break
        
        except Exception as e:
            print(f"Error: {e}")
        finally:
            if self.is_dragging:
                pyautogui.mouseUp()
                self.is_dragging = False
            self.cap.release()
            self.hands.close()
            try:
                cv2.destroyAllWindows()
            except cv2.error:
                pass

def parse_args():
    parser = argparse.ArgumentParser(description="Control your mouse with hand gestures")
    parser.add_argument("--camera", type=int, default=0, help="Webcam index (default: 0)")
    parser.add_argument(
        "--frame-reduction", type=int, default=100, metavar="PX",
        help="Active-area padding in pixels (default: 100)",
    )
    parser.add_argument(
        "--smoothening", type=int, default=5, metavar="N",
        help="Cursor smoothing strength, 1 is fastest (default: 5)",
    )
    parser.add_argument(
        "--preview-width", type=int, default=480, metavar="PX",
        help="Preview window width (default: 480)",
    )
    parser.add_argument(
        "--preview-height", type=int, default=360, metavar="PX",
        help="Preview window height (default: 360)",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.frame_reduction < 0 or args.frame_reduction >= 320:
        raise SystemExit("--frame-reduction must be between 0 and 319")
    if args.smoothening < 1:
        raise SystemExit("--smoothening must be at least 1")
    if args.preview_width < 240 or args.preview_height < 180:
        raise SystemExit("Preview size must be at least 240x180")
    try:
        VirtualMouse(
            args.camera,
            args.frame_reduction,
            args.smoothening,
            args.preview_width,
            args.preview_height,
        ).run()
    except RuntimeError as error:
        raise SystemExit(str(error))
