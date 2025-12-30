# luong xu ly nen cho camera va process
from PyQt6.QtCore import QThread, pyqtSignal
import cv2
import numpy as np


class CameraThread(QThread):
    # luong cho camera/rtsp
    frame_ready = pyqtSignal(np.ndarray)
    error_signal = pyqtSignal(str)
    
    def __init__(self, source=0):
        super().__init__()
        self.source = source  # 0 la webcam, hoac link rtsp
        self.running = False
        self.cap = None
    
    def run(self):
        self.cap = cv2.VideoCapture(self.source)
        if not self.cap.isOpened():
            self.error_signal.emit(f"khong the ket noi: {self.source}")
            return
        
        self.running = True
        while self.running and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                self.frame_ready.emit(frame)
            else:
                self.msleep(10)
        if self.cap:
            self.cap.release()
    
    def stop(self):
        self.running = False
        self.wait()


class ProcessingThread(QThread):
    # luong xu ly anh/video
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(str)
    error = pyqtSignal(str)
    
    def __init__(self, processor, file_path, is_video=False):
        super().__init__()
        self.processor = processor
        self.file_path = file_path
        self.is_video = is_video
    
    def run(self):
        try:
            if self.is_video:
                self.progress.emit(10, "dang tai models...")
                result = self.processor.process_video(self.file_path)
            else:
                self.progress.emit(50, "dang xu ly anh...")
                result = self.processor.process_image(self.file_path)
            self.finished.emit(result if result else "")
        except Exception as e:
            self.error.emit(str(e))
    
    def update_progress(self, percent, status):
        self.progress.emit(int(percent), status)
