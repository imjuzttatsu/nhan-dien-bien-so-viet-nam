# tab xu ly video
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
    QProgressBar, QFileDialog
)
from PyQt6.QtCore import Qt
import cv2

from ..widgets import get_icon, VideoPlayerWidget
from ..threads import ProcessingThread
from pytablericons import OutlineIcon


class VideoTab(QWidget):
    def __init__(self, parent_window):
        super().__init__()
        self.parent_window = parent_window
        self.current_video_path = None
        self.setup_ui()
    
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # hang nut bam
        btn_layout = QHBoxLayout()
        upload_btn = QPushButton("Chọn video")
        upload_btn.setIcon(get_icon(OutlineIcon.UPLOAD, 20))
        upload_btn.setObjectName("primary")
        upload_btn.clicked.connect(self.upload_video)
        btn_layout.addWidget(upload_btn)
        
        self.process_btn = QPushButton("Xử lý video")
        self.process_btn.setIcon(get_icon(OutlineIcon.SCAN, 20))
        self.process_btn.clicked.connect(self.process_video)
        self.process_btn.setEnabled(False)
        btn_layout.addWidget(self.process_btn)
        
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # preview video 2 ben
        videos_layout = QHBoxLayout()
        videos_layout.setSpacing(16)
        
        self.source_player = VideoPlayerWidget("Video gốc")
        videos_layout.addWidget(self.source_player)
        
        self.result_player = VideoPlayerWidget("Kết quả đã xử lý")
        videos_layout.addWidget(self.result_player)
        
        layout.addLayout(videos_layout, stretch=1)
        
        # thong tin video
        self.info_label = QLabel("")
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.info_label.setStyleSheet("color: #8b949e; font-size: 13px;")
        layout.addWidget(self.info_label)
        
        # thanh tien do
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.progress.setFixedHeight(10)
        layout.addWidget(self.progress)
        
        self.status = QLabel("")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status)
    
    def upload_video(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Chọn video", "", "Video Files (*.mp4 *.avi *.mov *.mkv)")
        if file_path:
            self.current_video_path = file_path
            
            # load vao player nguon
            self.source_player.load_video(file_path)
            self.result_player.clear()
            
            # lay thong tin video
            cap = cv2.VideoCapture(file_path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            duration = frames / fps if fps > 0 else 0
            cap.release()
            
            self.info_label.setText(f"{os.path.basename(file_path)} | {width}x{height} | {duration:.1f}s | {frames} frames | {fps:.1f} FPS")
            self.process_btn.setEnabled(True)
    
    def process_video(self):
        from src.unified_process import UnifiedProcessor
        
        self.source_player.pause()
        self.process_btn.setEnabled(False)
        self.progress.setVisible(True)
        self.progress.setValue(0)
        
        pw = self.parent_window
        self.processor = UnifiedProcessor(pw.output_dir, pw.device, pw.vehicle_conf, pw.plate_conf, pw.ocr_conf)
        self.processing_thread = ProcessingThread(self.processor, self.current_video_path, is_video=True)
        self.processing_thread.progress.connect(lambda v, s: (self.progress.setValue(v), self.status.setText(s)))
        self.processing_thread.finished.connect(self.on_finished)
        self.processing_thread.error.connect(self.on_error)
        self.processing_thread.start()
    
    def on_finished(self, result_path):
        self.progress.setVisible(False)
        self.process_btn.setEnabled(True)
        
        if result_path and os.path.exists(result_path):
            self.result_player.load_video(result_path)
            self.status.setText(f"Đã lưu: {os.path.basename(result_path)}")
            self.status.setStyleSheet("color: #238636;")
        else:
            self.status.setText("Lỗi xử lý video")
            self.status.setStyleSheet("color: #f85149;")
    
    def on_error(self, error_msg):
        self.progress.setVisible(False)
        self.process_btn.setEnabled(True)
        self.status.setText(f"Lỗi: {error_msg}")
        self.status.setStyleSheet("color: #f85149;")
