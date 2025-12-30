"""
Vietnamese License Plate OCR using YOLOv5 Character Detection.
Ported from License-Plate-Recognition repo (trungdinh22).

Supports both 1-line and 2-line Vietnamese plates.
"""
import math
import cv2
import numpy as np
import torch
import os
from pathlib import Path


class VNPlateOCR:
    # class nhan dien bien so xe
    
    def __init__(self, model_path: str, conf: float = 0.6, device: str = '0'):
        # khoi tao
        self.device = device
        self.conf = conf
        
        # load yolo model tu source local
        import sys
        yolov5_path = Path(__file__).resolve().parent.parent / "external" / "yolov5"
        if str(yolov5_path) not in sys.path:
            sys.path.append(str(yolov5_path))
            
        try:
            self.model = torch.hub.load(str(yolov5_path), 'custom', path=model_path, source='local')
        except Exception as e:
            print(f"Error loading model from local source: {e}")
            raise e

        self.model.conf = conf
        print(f"DEBUG: Model classes: {self.model.names}")
        
        # set thiet bi (gpu/cpu)
        if device != 'cpu' and torch.cuda.is_available():
            self.model.to(f'cuda:{device}')
    
    def _linear_equation(self, x1: float, y1: float, x2: float, y2: float):
        # tinh phuong trinh duong thang y = ax + b
        if x2 == x1:
            return 0, y1
        b = y1 - (y2 - y1) * x1 / (x2 - x1)
        a = (y1 - b) / x1 if x1 != 0 else 0
        return a, b
    
    def _check_point_linear(self, x: float, y: float, 
                            x1: float, y1: float, 
                            x2: float, y2: float,
                            tol: float = 3.0) -> bool:
        # kiem tra diem co thuoc duong thang khong
        a, b = self._linear_equation(x1, y1, x2, y2)
        y_pred = a * x + b
        return math.isclose(y_pred, y, abs_tol=tol)
    
    def _change_contrast(self, img: np.ndarray) -> np.ndarray:
        # tang tuong phan
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        l_channel, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        cl = clahe.apply(l_channel)
        limg = cv2.merge((cl, a, b))
        return cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
    
    def _rotate_image(self, image: np.ndarray, angle: float) -> np.ndarray:
        # xoay anh
        image_center = tuple(np.array(image.shape[1::-1]) / 2)
        rot_mat = cv2.getRotationMatrix2D(image_center, angle, 1.0)
        return cv2.warpAffine(image, rot_mat, image.shape[1::-1], flags=cv2.INTER_LINEAR)
    
    def _compute_skew(self, src_img: np.ndarray, center_thres: int) -> float:
        # tinh goc nghieng
        if len(src_img.shape) == 3:
            h, w, _ = src_img.shape
        else:
            h, w = src_img.shape
            
        img = cv2.medianBlur(src_img, 3)
        edges = cv2.Canny(img, threshold1=30, threshold2=100, apertureSize=3, L2gradient=True)
        lines = cv2.HoughLinesP(edges, 1, math.pi / 180, 30, minLineLength=w / 1.5, maxLineGap=h / 3.0)
        
        if lines is None:
            return 0.0
        
        min_line = float(h)
        min_line_pos = 0
        for i in range(len(lines)):
            for x1, y1, x2, y2 in lines[i]:
                center_point = [(x1 + x2) / 2, (y1 + y2) / 2]
                if center_thres == 1 and center_point[1] < 7:
                    continue
                if center_point[1] < min_line:
                    min_line = center_point[1]
                    min_line_pos = i
        
        angle = 0.0
        cnt = 0
        for x1, y1, x2, y2 in lines[min_line_pos]:
            ang = np.arctan2(y2 - y1, x2 - x1)
            if abs(ang) <= 30:
                angle += ang
                cnt += 1
        
        return (angle / cnt) * 180 / math.pi if cnt > 0 else 0.0
    
    def _deskew(self, src_img: np.ndarray, change_cons: int = 0, center_thres: int = 0) -> np.ndarray:
        # chinh thang anh
        if change_cons == 1:
            return self._rotate_image(src_img, self._compute_skew(self._change_contrast(src_img), center_thres))
        return self._rotate_image(src_img, self._compute_skew(src_img, center_thres))
    
    def read_plate(self, plate_image: np.ndarray) -> tuple:
        # doc bien so tu anh
        if plate_image is None or plate_image.size == 0:
            return "", 0.0
            
        # thu nhieu cach de doc chinh xac nhat
        best_result = ""
        best_conf = 0.0
        
        # 1. doc anh goc truoc (nhanh nhat)
        raw_text, raw_conf = self._read_plate_single(plate_image)
        if len(raw_text) >= 7 and raw_conf > 0.8:
            return raw_text, raw_conf
            
        # loc rac
        if len(raw_text) < 3:
             return raw_text, 0.0 
             
        if raw_conf < 0.4:
             return raw_text, raw_conf

        best_result = raw_text
        best_conf = raw_conf

        # 3. thu chinh thang anh roi doc
        try:
             deskewed = self._deskew(plate_image, change_cons=1, center_thres=1)
             text, conf = self._read_plate_single(deskewed)
             
             if len(text) > len(best_result) or (len(text) == len(best_result) and conf > best_conf):
                 best_result = text
                 best_conf = conf
        except Exception:
             pass
             
        return best_result, best_conf

    
    def _read_plate_single(self, plate_image: np.ndarray) -> tuple:
        # doc bien so tu 1 anh
        # chay yolo
        results = self.model(plate_image)
        
        # lay danh sach bbox: [x1, y1, x2, y2, conf, class]
        try:
            bb_list = results.pandas().xyxy[0].values.tolist()
        except Exception:
            return "", 0.0
        
        # kiem tra so luong ky tu (thuong bien vn co 7-10 ky tu)
        if len(bb_list) < 7 or len(bb_list) > 10:
             return "", 0.0
        
        # lay tam va class name
        center_list = []
        y_sum = 0
        h_sum = 0
        confidences = []
        
        for bb in bb_list:
            x1, y1, x2, y2, conf, cls, name = bb[0], bb[1], bb[2], bb[3], bb[4], bb[5], bb[6]
            x_c = (x1 + x2) / 2
            y_c = (y1 + y2) / 2
            height = y2 - y1
            y_sum += y_c
            h_sum += height
            center_list.append([x_c, y_c, name])
            confidences.append(conf)
        
        if len(center_list) == 0:
            return "", 0.0
        
        avg_conf = sum(confidences) / len(confidences)
        y_mean = y_sum / len(bb_list)
        avg_height = h_sum / len(bb_list)
        
        # dung sai dong
        dynamic_tol = max(3.0, avg_height * 0.3)
        
        # xac dinh loai bien (1 dong hay 2 dong)
        lp_type = "1"
        
        l_point = min(center_list, key=lambda x: x[0])
        r_point = max(center_list, key=lambda x: x[0])
        
        for ct in center_list:
            if l_point[0] != r_point[0]:
                if not self._check_point_linear(ct[0], ct[1], l_point[0], l_point[1], r_point[0], r_point[1], tol=dynamic_tol):
                    lp_type = "2"
                    break
        
        # ghep chuoi bien so
        license_plate = ""
        
        if lp_type == "2":
            # 2 dong: chia theo y trung binh, sap xep theo x
            line_1 = [c for c in center_list if c[1] <= y_mean]
            line_2 = [c for c in center_list if c[1] > y_mean]
            
            for char in sorted(line_1, key=lambda x: x[0]):
                license_plate += str(char[2])
            license_plate += "-"
            for char in sorted(line_2, key=lambda x: x[0]):
                license_plate += str(char[2])
        else:
            # 1 dong: sap xep tat ca theo x
            for char in sorted(center_list, key=lambda x: x[0]):
                license_plate += str(char[2])
        
        return license_plate, avg_conf
    
    def __call__(self, plate_images: list) -> list:
        # xu ly batch
        results = []
        for img in plate_images:
            text, conf = self.read_plate(img)
            results.append((text, conf))
        return results


# test function
if __name__ == "__main__":
    import sys
    
    # khoi tao ocr
    ocr = VNPlateOCR(
        model_path="weights/vn_char_ocr.pt",
        conf=0.5,
        device='0'
    )
    
    # test tren anh
    if len(sys.argv) > 1:
        img = cv2.imread(sys.argv[1])
        if img is not None:
            text, conf = ocr.read_plate(img)
            print(f"Plate: {text}, Confidence: {conf:.2f}")
        else:
            print("Could not read image")
    else:
        print("Usage: python vn_plate_ocr.py <image_path>")
