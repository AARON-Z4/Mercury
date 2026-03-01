import cv2
import numpy as np
from ultralytics import YOLO
import sys
import os

# Import the DB manager
from core.supabase_client import SupabaseManager

def process_video(video_source: str):
    print(f"Initializing Vision Engine processing for: {video_source}")
    
    # Check if the source is a camera index (digit) or a filepath
    if video_source.isdigit():
        cap_source = int(video_source)
    else:
        if not os.path.exists(video_source):
            print(f"Error: Video file not found at {video_source}")
            return
        cap_source = video_source

    # Load YOLOv8 model (this will automatically download the weights if not present)
    model = YOLO('yolov8n.pt') 
    
    # Initialize DB (Requires .env or environment variables SUPABASE_URL and SUPABASE_KEY to be set)
    db = SupabaseManager(tenant_id="default-tenant")
    
    # Initialize video capture
    cap = cv2.VideoCapture(cap_source)
    
    if not cap.isOpened():
        print("Error: Could not open video source.")
        return
        
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    
    print(f"Video Info: {width}x{height} @ {fps} FPS")

    # Set up some mock zones directly in the middle of the camera feed for demonstration
    from core.zones import ZoneManager
    zone_mgr = ZoneManager()
    
    margin = 50
    zone_mgr.add_zone("Left Zone", [
        (margin, margin), 
        (width // 2 - margin, margin), 
        (width // 2 - margin, height - margin), 
        (margin, height - margin)
    ])
    zone_mgr.add_zone("Right Zone", [
        (width // 2 + margin, margin), 
        (width - margin, margin), 
        (width - margin, height - margin), 
        (width // 2 + margin, height - margin)
    ])

    print("✅ System Ready. Press 'q' to quit.")

    # Dictionary to keep track of who is in what zone
    # Format: track_id -> { "zone": zone_string, "session_id": db_uuid }
    active_tracks = {}

    frame_count = 0
    from datetime import datetime
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
            
        # Draw zones on the frame
        frame = zone_mgr.draw_zones(frame)

        # Run YOLOv8 tracking on the frame, persisting tracks between frames
        results = model.track(frame, persist=True, tracker="bytetrack.yaml", classes=[0], verbose=False)
        annotated_frame = results[0].plot()

        # Extract bounding boxes and track IDs
        if results[0].boxes and results[0].boxes.id is not None:
            boxes = results[0].boxes.xyxy.cpu().numpy()
            track_ids = results[0].boxes.id.cpu().numpy()
            
            for box, track_id in zip(boxes, track_ids):
                track_id_str = str(int(track_id))
                
                # Calculate centroid of bounding box = feet position ideally, here we do center
                cx = int((box[0] + box[2]) / 2)
                cy = int((box[1] + box[3]) / 2)
                
                # Check which zone the person is in
                zones = zone_mgr.is_in_zone(cx, cy)
                current_zone = zones[0] if zones else None
                
                if track_id_str not in active_tracks:
                    # New person detected
                    print(f"👤 New person detected! Track ID: {track_id_str}")
                    sess_id = db.create_session(global_track_id=track_id_str)
                    
                    active_tracks[track_id_str] = {
                        "zone": None,
                        "session_id": sess_id,
                        "entered_at": None
                    }
                    
                track_state = active_tracks[track_id_str]
                
                # Did they change zones?
                if current_zone != track_state["zone"]:
                    # Log exit from previous zone
                    if track_state["zone"] is not None:
                        exit_time = datetime.utcnow().isoformat()
                        print(f"⬅️  Person {track_id_str} Exited {track_state['zone']}")
                        db.log_zone_event(track_state["session_id"], f"mock-zone-id-{track_state['zone']}", track_state["entered_at"], exit_time)
                        
                    # Log enter into new zone
                    if current_zone is not None:
                        enter_time = datetime.utcnow().isoformat()
                        print(f"➡️  Person {track_id_str} Entered {current_zone}")
                        # If active db connection, don't supply exit time yet
                        track_state["entered_at"] = enter_time
                        
                    track_state["zone"] = current_zone

        cv2.imshow("Vision Engine Demo", annotated_frame)
        
        # Break the loop if 'q' is pressed
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
            
        frame_count += 1
        
    cap.release()
    cv2.destroyAllWindows()
    print(f"Processing complete. Processed {frame_count} frames.")

if __name__ == "__main__":
    print("vision_engine/main.py starting...")
    if len(sys.argv) > 1:
        process_video(sys.argv[1])
    else:
        print("Usage: python main.py <0 for webcam | path_to_test_video.mp4>")
