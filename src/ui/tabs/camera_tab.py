# tab camera livestream
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
    QFrame, QComboBox, QLineEdit
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QImage
import cv2

from ..widgets import get_icon
from ..threads import CameraThread
from pytablericons import OutlineIcon


class CameraTab(QWidget):
    def __init__(self, parent_window):
        super().__init__()
        self.parent_window = parent_window
        self.camera_thread = None
        self.current_frame = None
        self._camera_connected = False
        self.setup_ui()
    
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # lua chon nguon
        source_layout = QHBoxLayout()
        
        source_label = QLabel("Nguồn:")
        source_label.setStyleSheet("font-weight: bold;")
        source_layout.addWidget(source_label)
        
        self.source_combo = QComboBox()
        self.source_combo.addItems(["Webcam", "Camera IP (RTSP)"])
        self.source_combo.currentIndexChanged.connect(self.on_source_changed)
        self.source_combo.setFixedWidth(180)
        source_layout.addWidget(self.source_combo)
        
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("rtsp://192.168.1.100:554/stream")
        self.url_input.setVisible(False)
        source_layout.addWidget(self.url_input, stretch=1)
        
        source_layout.addStretch()
        layout.addLayout(source_layout)
        
        # nut bam
        btn_layout = QHBoxLayout()
        self.start_btn = QPushButton("Kết nối")
        self.start_btn.setIcon(get_icon(OutlineIcon.PLAYER_PLAY, 20))
        self.start_btn.setObjectName("primary")
        self.start_btn.clicked.connect(self.start_camera)
        btn_layout.addWidget(self.start_btn)
        
        self.stop_btn = QPushButton("Ngắt kết nối")
        self.stop_btn.setIcon(get_icon(OutlineIcon.PLAYER_STOP, 20))
        self.stop_btn.setObjectName("danger")
        self.stop_btn.clicked.connect(self.stop_camera)
        self.stop_btn.setEnabled(False)
        btn_layout.addWidget(self.stop_btn)
        
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # khung hien thi live
        camera_frame = QFrame()
        camera_frame.setObjectName("preview")
        camera_layout = QVBoxLayout(camera_frame)
        
        output_title = QLabel("Live Detection Output")
        output_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        output_title.setStyleSheet("font-weight: bold; font-size: 16px;")
        camera_layout.addWidget(output_title)
        
        self.camera_label = QLabel("Chưa kết nối camera")
        self.camera_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.camera_label.setMinimumSize(800, 500)
        self.camera_label.setStyleSheet("font-size: 16px; color: #8b949e;")
        camera_layout.addWidget(self.camera_label)
        
        layout.addWidget(camera_frame, stretch=1)
        
        # trang thai
        self.status = QLabel("")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status)
    
    def on_source_changed(self, index):
        self.url_input.setVisible(index == 1)
    
    def start_camera(self):
        # xac dinh nguon
        if self.source_combo.currentIndex() == 0:
            source = 0
        else:
            source = self.url_input.text().strip()
            if not source:
                self.status.setText("Vui lòng nhập URL camera")
                self.status.setStyleSheet("color: #f85149;")
                return
        
        self.camera_thread = CameraThread(source)
        self.camera_thread.frame_ready.connect(self.update_frame)
        self.camera_thread.error_signal.connect(self.on_error)
        self.camera_thread.start()
        
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.source_combo.setEnabled(False)
        self.url_input.setEnabled(False)
        
        source_name = "Webcam" if source == 0 else source
        self.status.setText(f"Đang kết nối: {source_name}")
        self.status.setStyleSheet("color: #c9d1d9;")
    
    def on_error(self, error_msg):
        self.status.setText(error_msg)
        self.status.setStyleSheet("color: #f85149;")
        self.stop_camera()
    
    def stop_camera(self):
        if self.camera_thread:
            self.camera_thread.stop()
            self.camera_thread = None
        
        self.camera_label.clear()
        self.camera_label.setText("Chưa kết nối camera")
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.source_combo.setEnabled(True)
        self.url_input.setEnabled(True)
        self._camera_connected = False
        self.status.setText("")
    
    def update_frame(self, frame):
        self.current_frame = frame.copy()
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = frame_rgb.shape
        qimg = QImage(frame_rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qimg)
        scaled = pixmap.scaled(800, 500, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.camera_label.setPixmap(scaled)
        
        if not self._camera_connected:
            self._camera_connected = True
            self.status.setText("Đã kết nối - Đang stream")
            self.status.setStyleSheet("color: #238636;")
    
    def cleanup(self):
        # don dep tai nguyen khi dong
        if self.camera_thread:
            self.camera_thread.stop()
