import cv2
import numpy as np
import mediapipe as mp
from collections import deque
import math
import time
import os

# --- Configuration & Constants ---
MAX_DEQUE_LEN = 1024
# Colors: Blue, Green, Red, Yellow
COLORS = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (0, 255, 255)] 

def draw_ui_elements(frame):
    """Draws 8 buttons shifted down by 40px to peek out of the black bar."""
    # Rectangles (Y starts at 41, ends at 105)
    cv2.rectangle(frame, (10, 41), (80, 105), (0, 0, 0), 2)        # CLEAR
    cv2.rectangle(frame, (90, 41), (160, 105), (0, 0, 0), 2)       # UNDO
    cv2.rectangle(frame, (170, 41), (240, 105), (255, 0, 0), 2)    # BLUE
    cv2.rectangle(frame, (250, 41), (320, 105), (0, 255, 0), 2)    # GREEN
    cv2.rectangle(frame, (330, 41), (400, 105), (0, 0, 255), 2)    # RED
    cv2.rectangle(frame, (410, 41), (480, 105), (0, 255, 255), 2)  # YELLOW
    cv2.rectangle(frame, (490, 41), (560, 105), (128, 128, 128), 2)# ERASER
    cv2.rectangle(frame, (570, 41), (635, 105), (0, 0, 0), 2)      # SAVE

    # Labels (Color changed to Black (0,0,0) and thickness increased to 2)
    cv2.putText(frame, "CLEAR", (20, 73), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 2, cv2.LINE_AA)
    cv2.putText(frame, "UNDO", (105, 73), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 2, cv2.LINE_AA)
    cv2.putText(frame, "BLUE", (185, 73), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 2, cv2.LINE_AA)
    cv2.putText(frame, "GREEN", (260, 73), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 2, cv2.LINE_AA)
    cv2.putText(frame, "RED", (350, 73), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 2, cv2.LINE_AA)
    cv2.putText(frame, "YELLOW", (415, 73), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 2, cv2.LINE_AA)
    cv2.putText(frame, "ERASER", (495, 73), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 2, cv2.LINE_AA)
    cv2.putText(frame, "SAVE", (580, 73), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 2, cv2.LINE_AA)
    
    return frame

def start_new_stroke(strokes_list, color_idx):
    """Appends a new empty stroke dictionary to the global timeline."""
    strokes_list.append({
        'color': COLORS[color_idx] if color_idx < 4 else (255, 255, 255),
        'points': deque(maxlen=MAX_DEQUE_LEN)
    })

def render_drawings(frame, paint_window, canvas_strokes):
    """Draws all strokes from the chronological timeline."""
    for stroke in canvas_strokes:
        color = stroke['color']
        points = stroke['points']
        for k in range(1, len(points)):
            # Skip if a segment was erased
            if points[k - 1] is None or points[k] is None:
                continue
            cv2.line(frame, points[k - 1], points[k], color, 2)
            cv2.line(paint_window, points[k - 1], points[k], color, 2)

def main():
    # --- State Initialization ---
    color_index = 0
    canvas_strokes = []
    start_new_stroke(canvas_strokes, color_index)
    
    # Timing variables to prevent rapid-fire triggering
    last_undo_time = 0 
    last_save_time = 0
    show_save_text_until = 0 # Used for visual feedback
    
    cv2.namedWindow('Paint', cv2.WINDOW_AUTOSIZE)

    # --- MediaPipe Initialization ---
    mp_hands = mp.solutions.hands
    hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
    mp_draw = mp.solutions.drawing_utils

# --- Webcam Initialization ---
    cap = cv2.VideoCapture(0) # (You might be using 1 or 2 for your phone camera)
    
    if not cap.isOpened():
        print("Cannot open camera")
        return

    # Determine the directory where the script is located to save images reliably
    save_directory = r"C:\Users\aadarsh jha\Desktop\Minor Project 2\Saves"

    while True:
        ret, frame = cap.read()
        if not ret: break

        frame = cv2.flip(frame, 1)

        frame = cv2.resize(frame, (640, 480))

        # This draws the solid white background at the BOTTOM
        cv2.rectangle(frame, (0, 415), (640, 480), (255, 255, 255), -1)

        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        paint_window = np.ones((480, 640, 3), dtype=np.uint8) * 255
        frame = draw_ui_elements(frame)

        result = hands.process(frame_rgb)
        save_trigger = False

        if result.multi_hand_landmarks:
            for hand_landmarks in result.multi_hand_landmarks:
                mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
                
                index_finger = (int(hand_landmarks.landmark[8].x * 640), int(hand_landmarks.landmark[8].y * 480))
                thumb = (int(hand_landmarks.landmark[4].x * 640), int(hand_landmarks.landmark[4].y * 480))
                center = index_finger

                cv2.circle(frame, center, 3, (0, 255, 0), -1)

                # Logic 1: Stop Drawing (Thumb and index close together)
                if thumb[1] - center[1] < 30:
                    if len(canvas_strokes[-1]['points']) > 0:
                        start_new_stroke(canvas_strokes, color_index)
                
                # Logic 2: UI Interaction (Shifted down for webcam letterbox)
                elif center[1] <= 105:
                    if 10 <= center[0] <= 80:  # CLEAR
                        canvas_strokes.clear()
                        start_new_stroke(canvas_strokes, color_index)
                    elif 90 <= center[0] <= 160: # UNDO
                        current_time = time.time()
                        if current_time - last_undo_time > 0.5:
                            if len(canvas_strokes) > 1:
                                canvas_strokes.pop() 
                                canvas_strokes.pop() 
                            elif len(canvas_strokes) == 1:
                                canvas_strokes.clear() 
                            
                            start_new_stroke(canvas_strokes, color_index)
                            last_undo_time = current_time
                    elif 170 <= center[0] <= 240: color_index = 0  # BLUE
                    elif 250 <= center[0] <= 320: color_index = 1  # GREEN
                    elif 330 <= center[0] <= 400: color_index = 2  # RED
                    elif 410 <= center[0] <= 480: color_index = 3  # YELLOW
                    elif 490 <= center[0] <= 560: color_index = 4  # ERASER
                    elif 570 <= center[0] <= 635: # SAVE
                        current_time = time.time()
                        # Add a 1-second cooldown so it doesn't save 30 times a second
                        if current_time - last_save_time > 1.0:
                            save_trigger = True
                            last_save_time = current_time
                            show_save_text_until = current_time + 2.0 # Show text for 2 seconds
                    
                    # Update active stroke color if changed via UI
                    if 170 <= center[0] <= 560:
                        if len(canvas_strokes[-1]['points']) == 0:
                            canvas_strokes[-1]['color'] = COLORS[color_index] if color_index < 4 else (255,255,255)
                        else:
                            start_new_stroke(canvas_strokes, color_index)
                
                # Logic 3: Drawing / Erasing
                else:
                    if color_index < 4:
                        canvas_strokes[-1]['points'].appendleft(center)
                    elif color_index == 4: 
                        cv2.circle(frame, center, 20, (0, 0, 0), 2) # Eraser cursor
                        for stroke in canvas_strokes:
                            for i in range(len(stroke['points'])):
                                if stroke['points'][i] is not None:
                                    dist = math.hypot(stroke['points'][i][0] - center[0], stroke['points'][i][1] - center[1])
                                    if dist < 20: 
                                        stroke['points'][i] = None

        else:
            # Break line if hand leaves frame
            if len(canvas_strokes[-1]['points']) > 0:
                start_new_stroke(canvas_strokes, color_index)

        # --- Rendering ---
        render_drawings(frame, paint_window, canvas_strokes)
        
        # --- Save Execution ---
        if save_trigger:
            timestamp = int(time.time())
            filename = os.path.join(save_directory, f"air_canvas_{timestamp}.png")
            cv2.imwrite(filename, paint_window)
            print(f"Clean Drawing Saved to: {filename}")

        # --- Visual Feedback Overlay ---
        if time.time() < show_save_text_until:
            cv2.putText(frame, "IMAGE SAVED!", (460, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 200, 0), 2, cv2.LINE_AA)

        cv2.imshow("Output", frame)
        cv2.imshow("Paint", paint_window)

        if cv2.waitKey(1) == ord('q'): break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()