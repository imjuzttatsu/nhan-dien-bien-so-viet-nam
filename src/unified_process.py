import argparse
import os
import sys
import cv2
import torch
import numpy as np
import subprocess
from pathlib import Path

# them duong dan root vao he thong
BASE_DIR = Path(__file__).resolve().parent # src/
ROOT_DIR = BASE_DIR.parent # test/
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

# import yolo cho nhan dien phuong tien
from ultralytics import YOLO

# import module cua minh
from src.vn_plate_ocr import VNPlateOCR

class UnifiedProcessor:
    def __init__(self, output_dir, device='0', vehicle_conf=0.4, plate_conf=0.3, ocr_conf=0.4):
        self.output_dir = output_dir
        self.device = device
        self.vehicle_conf = vehicle_conf
        self.plate_conf = plate_conf
        self.ocr_conf = ocr_conf
        self.models_loaded = {}
        os.makedirs(output_dir, exist_ok=True)
        print(f"UnifiedProcessor initialized. Output: {output_dir}")

    def load_plate_model(self):
        # load model nhan dien bien so
        if 'plate' not in self.models_loaded:
            print("Loading Plate Detector (Custom YOLOv5)...")
            model_path = ROOT_DIR / 'models' / 'LP_detector.pt'
            
            # dung yolov5 local cho on dinh
            yolov5_path = ROOT_DIR / 'external' / 'yolov5'
            
            try:
                self.models_loaded['plate'] = torch.hub.load(
                    str(yolov5_path), 'custom', 
                    path=str(model_path), 
                    source='local',
                    force_reload=False
                )
            except Exception as e:
                print(f"Error loading Plate Detector: {e}")
                # neu loi thi thu load online
                try:
                    print("Attempting to load Plate Detector from online repository...")
                    self.models_loaded['plate'] = torch.hub.load(
                        'ultralytics/yolov5', 'custom', 
                        path=str(model_path), 
                        force_reload=False
                    )
                except Exception as e2:
                    print(f"Online load also failed: {e2}")
                    raise e2
        return self.models_loaded['plate']

    def load_ocr_model(self):
        # load model doc chu
        if 'ocr' not in self.models_loaded:
            print("Loading OCR Model...")
            self.models_loaded['ocr'] = VNPlateOCR(
                model_path=str(ROOT_DIR / 'models' / 'LP_ocr.pt'), 
                conf=self.ocr_conf, 
                device=self.device
            )
        return self.models_loaded['ocr']

    def load_vehicle_model(self):
        # load model nhan dien phuong tien
        if 'vehicle' not in self.models_loaded:
            print("Loading Vehicle Detector (YOLOv8)...")
            vehicle_model_path = ROOT_DIR / 'models' / 'vehicle_yolov8s_640.pt'
            
            # dung yolo cua ultralytics
            self.models_loaded['vehicle'] = YOLO(str(vehicle_model_path))
        return self.models_loaded['vehicle']

    def load_tracker(self):
        # khoi tao bo theo doi deepsort
        if 'tracker' not in self.models_loaded:
            print("Initializing DeepSORT Tracker...")
            tracking_path = ROOT_DIR / 'external' / 'tracking'
            if str(tracking_path) not in sys.path:
                sys.path.append(str(tracking_path))
            
            from deep_sort.deep_sort import DeepSort
            self.models_loaded['tracker'] = DeepSort(
                model_path=str(ROOT_DIR / 'external/tracking/deep_sort/deep/checkpoint/ckpt.t7'), 
                max_dist=0.2, min_confidence=0.3, nms_max_overlap=1.0, 
                max_iou_distance=0.7, max_age=70, n_init=3, nn_budget=100, 
                use_cuda=(self.device != 'cpu' and torch.cuda.is_available())
            )
        return self.models_loaded['tracker']

    def process_image(self, img_path):
        """
        xu ly anh: nhan dien bien so -> doc chu
        """
        filename = os.path.basename(img_path)
        print(f"Processing Image: {filename}")
        
        frame = cv2.imread(img_path)
        if frame is None:
            print(f"Error reading {img_path}")
            return

        plate_model = self.load_plate_model()
        ocr_model = self.load_ocr_model()

        # nhan dien bien so
        results = plate_model(frame)
        detections = results.pandas().xyxy[0]
        
        found = False
        for _, row in detections.iterrows():
            if row['confidence'] > self.plate_conf:
                x1, y1, x2, y2 = int(row['xmin']), int(row['ymin']), int(row['xmax']), int(row['ymax'])
                
                # cat bien so va doc ocr
                plate_img = frame[y1:y2, x1:x2]
                text, conf = ocr_model.read_plate(plate_img)
                
                # ve khung
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                if text:
                    label = f"{text} ({conf:.2f})"
                    cv2.putText(frame, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    found = True
                    print(f"  Found: {label}")
                else:
                    cv2.putText(frame, "Plate Detected", (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        save_path = os.path.join(self.output_dir, filename)
        cv2.imwrite(save_path, frame)
        if not found:
            print("  No plate found (or low confidence).")
        
        return save_path

    def process_video(self, video_path):
        """
        xu ly video: nhan dien xe -> tracking -> nhan dien bien -> ocr
        """
        filename = os.path.basename(video_path)
        print(f"Processing Video: {filename}")
        
        # dung file tam roi convert sang h264 sau
        temp_path = os.path.join(self.output_dir, f"_temp_{filename}")
        save_path = os.path.join(self.output_dir, filename)
        
        vehicle_model = self.load_vehicle_model()
        plate_model = self.load_plate_model()
        ocr_model = self.load_ocr_model()
        tracker = self.load_tracker()

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened(): return None

        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        out = cv2.VideoWriter(temp_path, cv2.VideoWriter_fourcc(*'mp4v'), fps, (width, height))

        frame_count = 0
        plate_history = {}  # luu lich su bien so theo id

        print(f"  Total frames to process: {total_frames}")

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret: break
            frame_count += 1
            
            # in tien do moi 30 frame
            if frame_count % 30 == 0: 
                print(f"  Processing frame {frame_count}/{total_frames} ({100*frame_count//total_frames}%)...")

            # 1. nhan dien phuong tien
            v_results = vehicle_model(frame, verbose=False)[0]
            detections = []
            confidences = []
            for box in v_results.boxes:
                if float(box.conf[0]) > self.vehicle_conf:
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    w = x2 - x1
                    h = y2 - y1
                    cx = x1 + w/2
                    cy = y1 + h/2
                    detections.append([cx, cy, w, h])
                    confidences.append(float(box.conf[0]))

            # 2. cap nhat tracker
            tracks = tracker.update(np.array(detections) if detections else np.empty((0, 4)), confidences, frame)

            for track in tracks:
                x1, y1, x2, y2, track_id = int(track[0]), int(track[1]), int(track[2]), int(track[3]), int(track[4])
                
                # ve khung xe
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(frame, f"ID: {track_id}", (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

                # 3. nhan dien bien so trong vung xe
                crop = frame[max(0,y1):min(height,y2), max(0,x1):min(width,x2)]
                if crop.size == 0: continue
                
                try:
                    p_results = plate_model(crop)
                    for _, row in p_results.pandas().xyxy[0].iterrows():
                        if row['confidence'] > self.plate_conf:
                            px1, py1, px2, py2 = int(row['xmin']), int(row['ymin']), int(row['xmax']), int(row['ymax'])
                            gx1, gy1, gx2, gy2 = px1+x1, py1+y1, px2+x1, py2+y1
                            
                            # 4. doc ocr
                            plate_img = frame[gy1:gy2, gx1:gx2]
                            text, conf = ocr_model.read_plate(plate_img)
                            
                            if text:
                                # khoi tao history neu chua co
                                if track_id not in plate_history:
                                    plate_history[track_id] = {
                                        'buffer': [],
                                        'text': text,
                                        'conf': conf,
                                        'plate_box': (gx1, gy1, gx2, gy2)
                                    }
                                
                                # co che weighted voting: luu (text, conf) va tinh tong confidence
                                history = plate_history[track_id]
                                history['buffer'].append((text, conf))  # luu ca confidence
                                if len(history['buffer']) > 15:
                                    history['buffer'].pop(0)
                                
                                # tinh tong confidence cho moi ket qua
                                scores = {}
                                for t, c in history['buffer']:
                                    scores[t] = scores.get(t, 0) + c  # cong don confidence
                                
                                # chon ket qua co tong confidence cao nhat
                                best_text = max(scores, key=scores.get)
                                best_score = scores[best_text] / len([x for x in history['buffer'] if x[0] == best_text])
                                
                                # cap nhat text hien thi
                                history['text'] = best_text
                                history['conf'] = best_score  # confidence trung binh cua best_text
                                history['plate_box'] = (gx1, gy1, gx2, gy2)
                            
                            # ve khung bien so
                            cv2.rectangle(frame, (gx1, gy1), (gx2, gy2), (0, 0, 255), 2)
                            
                            # hien thi ket qua ocr
                            if track_id in plate_history:
                                info = plate_history[track_id]
                                label = f"{info['text']} {info['conf']:.2f}"
                                cv2.putText(frame, label, (gx1, gy2 + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                except Exception as e:
                    pass


            out.write(frame)

        cap.release()
        out.release()
        print(f"  Finished processing {filename}")
        
        # convert sang h264 de xem tren web/app
        print(f"  Converting to H.264 for browser preview...")
        try:
            import imageio_ffmpeg
            ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
            
            result = subprocess.run([
                ffmpeg_path, '-i', temp_path,
                '-c:v', 'libx264', '-preset', 'fast', '-crf', '23',
                '-c:a', 'copy', '-y', save_path
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                os.remove(temp_path)  # xoa file tam
                print(f"  Converted to H.264: {save_path}")
            else:
                print(f"  FFmpeg conversion failed, keeping mp4v version")
                os.rename(temp_path, save_path)
        except Exception as e:
            print(f"  Conversion error: {e}, keeping mp4v version")
            if os.path.exists(temp_path):
                os.rename(temp_path, save_path)
        
        return save_path

    def run(self, input_path):
        files = []
        if os.path.isfile(input_path):
            files = [input_path]
        elif os.path.isdir(input_path):
            for root, dirs, filenames in os.walk(input_path):
                for f in filenames:
                    files.append(os.path.join(root, f))
            files.sort()
        else:
            print("Invalid input path")
            return

        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext in ['.jpg', '.jpeg', '.png', '.bmp']:
                self.process_image(f)
            elif ext in ['.mp4', '.avi', '.mov', '.mkv']:
                self.process_video(f)

def main():
    parser = argparse.ArgumentParser(description="Unified Media Processor (Image & Video)")
    parser.add_argument("--input", type=str, required=True, help="Input file or folder")
    parser.add_argument("--output", type=str, default="output_unified", help="Output folder")
    parser.add_argument("--device", type=str, default="0", help="Device (0 or cpu)")
    args = parser.parse_args()

    processor = UnifiedProcessor(args.output, args.device)
    processor.run(args.input)

if __name__ == "__main__":
    main()
