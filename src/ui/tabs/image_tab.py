# tab xu ly anh
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
    QFrame, QProgressBar, QFileDialog
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap

from ..widgets import get_icon
from ..threads import ProcessingThread
from pytablericons import OutlineIcon


class ImageTab(QWidget):
    def __init__(self, parent_window):
        super().__init__()
        self.parent_window = parent_window
        self.current_image_path = None
        self.setup_ui()
    
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # hang nut bam
        btn_layout = QHBoxLayout()
        upload_btn = QPushButton("Chọn ảnh")
        upload_btn.setIcon(get_icon(OutlineIcon.UPLOAD, 20))
        upload_btn.setObjectName("primary")
        upload_btn.clicked.connect(self.upload_image)
        btn_layout.addWidget(upload_btn)
        
        self.process_btn = QPushButton("Nhận dạng biển số")
        self.process_btn.setIcon(get_icon(OutlineIcon.SCAN, 20))
        self.process_btn.clicked.connect(self.process_image)
        self.process_btn.setEnabled(False)
        btn_layout.addWidget(self.process_btn)
        
        open_folder_btn = QPushButton("Mở thư mục output")
        open_folder_btn.setIcon(get_icon(OutlineIcon.FOLDER, 20))
        open_folder_btn.clicked.connect(lambda: os.startfile(self.parent_window.output_dir))
        btn_layout.addWidget(open_folder_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # preview anh 2 ben
        preview_layout = QHBoxLayout()
        
        # anh goc
        orig_frame = QFrame()
        orig_frame.setObjectName("preview")
        orig_layout = QVBoxLayout(orig_frame)
        orig_title = QLabel("Ảnh gốc")
        orig_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        orig_title.setStyleSheet("font-weight: bold; font-size: 16px;")
        orig_layout.addWidget(orig_title)
        self.original_label = QLabel("Chọn ảnh để xử lý")
        self.original_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.original_label.setMinimumSize(500, 350)
        self.original_label.setStyleSheet("color: #8b949e;")
        orig_layout.addWidget(self.original_label)
        preview_layout.addWidget(orig_frame)
        
        # ket qua
        result_frame = QFrame()
        result_frame.setObjectName("preview")
        result_layout = QVBoxLayout(result_frame)
        result_title = QLabel("Kết quả")
        result_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        result_title.setStyleSheet("font-weight: bold; font-size: 16px;")
        result_layout.addWidget(result_title)
        self.result_label = QLabel("Chưa có kết quả")
        self.result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.result_label.setMinimumSize(500, 350)
        self.result_label.setStyleSheet("color: #8b949e;")
        result_layout.addWidget(self.result_label)
        preview_layout.addWidget(result_frame)
        
        layout.addLayout(preview_layout, stretch=1)
        
        # thanh tien do
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.progress.setFixedHeight(10)
        layout.addWidget(self.progress)
        
        self.status = QLabel("")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status)
    
    def upload_image(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Chọn ảnh", "", "Image Files (*.jpg *.jpeg *.png *.bmp)")
        if file_path:
            self.current_image_path = file_path
            pixmap = QPixmap(file_path)
            scaled = pixmap.scaled(500, 350, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.original_label.setPixmap(scaled)
            self.result_label.clear()
            self.result_label.setText("")
            self.process_btn.setEnabled(True)
            self.status.setText(f"Đã chọn: {os.path.basename(file_path)}")
            self.status.setStyleSheet("color: #c9d1d9;")
    
    def process_image(self):
        from src.unified_process import UnifiedProcessor
        
        self.process_btn.setEnabled(False)
        self.progress.setVisible(True)
        self.progress.setValue(0)
        
        pw = self.parent_window
        self.processor = UnifiedProcessor(pw.output_dir, pw.device, pw.vehicle_conf, pw.plate_conf, pw.ocr_conf)
        self.processing_thread = ProcessingThread(self.processor, self.current_image_path, is_video=False)
        self.processing_thread.progress.connect(lambda v, s: (self.progress.setValue(v), self.status.setText(s)))
        self.processing_thread.finished.connect(self.on_finished)
        self.processing_thread.error.connect(self.on_error)
        self.processing_thread.start()
    
    def on_finished(self, result_path):
        self.progress.setVisible(False)
        self.process_btn.setEnabled(True)
        
        if result_path and os.path.exists(result_path):
            pixmap = QPixmap(result_path)
            scaled = pixmap.scaled(500, 350, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.result_label.setPixmap(scaled)
            self.status.setText("Hoàn tất!")
            self.status.setStyleSheet("color: #238636;")
        else:
            self.status.setText("Không tìm thấy biển số")
            self.status.setStyleSheet("color: #f85149;")
    
    def on_error(self, error_msg):
        self.progress.setVisible(False)
        self.process_btn.setEnabled(True)
        self.status.setText(f"Lỗi: {error_msg}")
        self.status.setStyleSheet("color: #f85149;")
