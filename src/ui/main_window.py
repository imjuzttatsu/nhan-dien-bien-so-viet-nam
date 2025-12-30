# cua so chinh cua ung dung
import os
import torch
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QLabel, QSlider, QComboBox, QTabWidget, QGroupBox, QFrame, QSplitter
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from .styles import get_stylesheet
from .widgets import get_icon
from .tabs.image_tab import ImageTab
from .tabs.video_tab import VideoTab
from .tabs.camera_tab import CameraTab
from pytablericons import OutlineIcon


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Nhận Dạng Biển Số Xe Việt Nam")
        self.setMinimumSize(1400, 900)
        self.setStyleSheet(get_stylesheet())
        
        # cai dat mac dinh
        self.output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "output")
        os.makedirs(self.output_dir, exist_ok=True)
        self.device = '0' if torch.cuda.is_available() else 'cpu'
        self.vehicle_conf = 0.4
        self.plate_conf = 0.3
        self.ocr_conf = 0.4
        
        self.setup_ui()
    
    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # thanh ben
        main_layout.addWidget(self.create_sidebar())
        
        # noi dung chinh
        main_layout.addWidget(self.create_content(), stretch=1)
    
    def create_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(320)
        layout = QVBoxLayout(sidebar)
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # tieu de
        title = QLabel("VN Plate OCR")
        title.setObjectName("title")
        layout.addWidget(title)
        
        subtitle = QLabel("Nhận dạng biển số xe Việt Nam")
        subtitle.setObjectName("subtitle")
        layout.addWidget(subtitle)
        
        layout.addSpacing(20)
        
        # chon thiet bi
        device_group = QGroupBox("Thiết bị xử lý")
        device_layout = QVBoxLayout(device_group)
        self.device_combo = QComboBox()
        
        if torch.cuda.is_available():
            gpu_name = torch.cuda.get_device_name(0)
            self.device_combo.addItems([f"GPU: {gpu_name}", "CPU"])
        else:
            self.device_combo.addItems(["CPU (GPU không khả dụng)"])
        
        self.device_combo.currentIndexChanged.connect(self.on_device_changed)
        device_layout.addWidget(self.device_combo)
        layout.addWidget(device_group)
        
        # slider do tin cay
        conf_group = QGroupBox("Ngưỡng tin cậy")
        conf_layout = QVBoxLayout(conf_group)
        
        # phat hien phuong tien
        conf_layout.addWidget(QLabel("Phát hiện phương tiện"))
        self.vehicle_slider = QSlider(Qt.Orientation.Horizontal)
        self.vehicle_slider.setRange(10, 90)
        self.vehicle_slider.setValue(40)
        self.vehicle_label = QLabel("40%")
        self.vehicle_slider.valueChanged.connect(lambda v: (setattr(self, 'vehicle_conf', v/100), self.vehicle_label.setText(f"{v}%")))
        slider_layout = QHBoxLayout()
        slider_layout.addWidget(self.vehicle_slider)
        slider_layout.addWidget(self.vehicle_label)
        conf_layout.addLayout(slider_layout)
        
        # phat hien bien so
        conf_layout.addWidget(QLabel("Phát hiện biển số"))
        self.plate_slider = QSlider(Qt.Orientation.Horizontal)
        self.plate_slider.setRange(10, 90)
        self.plate_slider.setValue(30)
        self.plate_label = QLabel("30%")
        self.plate_slider.valueChanged.connect(lambda v: (setattr(self, 'plate_conf', v/100), self.plate_label.setText(f"{v}%")))
        slider_layout2 = QHBoxLayout()
        slider_layout2.addWidget(self.plate_slider)
        slider_layout2.addWidget(self.plate_label)
        conf_layout.addLayout(slider_layout2)
        
        # nhan dang ocr
        conf_layout.addWidget(QLabel("Nhận dạng ký tự"))
        self.ocr_slider = QSlider(Qt.Orientation.Horizontal)
        self.ocr_slider.setRange(10, 90)
        self.ocr_slider.setValue(40)
        self.ocr_label = QLabel("40%")
        self.ocr_slider.valueChanged.connect(lambda v: (setattr(self, 'ocr_conf', v/100), self.ocr_label.setText(f"{v}%")))
        slider_layout3 = QHBoxLayout()
        slider_layout3.addWidget(self.ocr_slider)
        slider_layout3.addWidget(self.ocr_label)
        conf_layout.addLayout(slider_layout3)
        
        layout.addWidget(conf_group)
        layout.addStretch()
        
        # thong tin output
        info = QLabel(f"Output: {self.output_dir}")
        info.setStyleSheet("color: #8b949e; font-size: 11px;")
        info.setWordWrap(True)
        layout.addWidget(info)
        
        return sidebar
    
    def create_content(self):
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # tab menu
        tabs = QTabWidget()
        
        self.image_tab = ImageTab(self)
        self.video_tab = VideoTab(self)
        self.camera_tab = CameraTab(self)
        
        tabs.addTab(self.image_tab, get_icon(OutlineIcon.PHOTO, 20), "Xử lý ảnh")
        tabs.addTab(self.video_tab, get_icon(OutlineIcon.VIDEO, 20), "Xử lý video")
        tabs.addTab(self.camera_tab, get_icon(OutlineIcon.CAMERA, 20), "Camera trực tiếp")
        
        layout.addWidget(tabs)
        return content
    
    def on_device_changed(self, index):
        self.device = '0' if index == 0 and torch.cuda.is_available() else 'cpu'
    
    def closeEvent(self, event):
        self.camera_tab.cleanup()
        event.accept()
