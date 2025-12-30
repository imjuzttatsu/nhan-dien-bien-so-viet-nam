# widget tuy chinh cho app
from PyQt6.QtWidgets import QLabel, QFrame, QVBoxLayout, QHBoxLayout, QSlider, QPushButton, QWidget
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QByteArray, QBuffer
from PyQt6.QtGui import QPixmap, QImage, QColor, QIcon
import cv2
import io

# import icon helper
from pytablericons import OutlineIcon, TablerIcons


def get_icon(icon_type, size=24):
    # lay icon tu pytablericons (tra ve pil image, can convert)
    pil_image = TablerIcons.load(icon_type, size=size, color="#c9d1d9", stroke_width=1.5)
    
    # doi tu pil image sang qicon
    buffer = io.BytesIO()
    pil_image.save(buffer, format='PNG')
    buffer.seek(0)
    
    qimage = QImage()
    qimage.loadFromData(buffer.read())
    pixmap = QPixmap.fromImage(qimage)
    return QIcon(pixmap)


class ClickableVideoLabel(QLabel):
    # qlabel co the click duoc de phat video
    clicked = pyqtSignal()
    
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._pixmap = None
        self._show_play_icon = True
    
    def set_video_frame(self, pixmap, show_play_icon=True):
        # set frame video voi icon play
        self._pixmap = pixmap
        self._show_play_icon = show_play_icon
        self.update_display()
    
    def update_display(self):
        if self._pixmap:
            if self._show_play_icon:
                # tao overlay voi nut play
                result = QPixmap(self._pixmap.size())
                result.fill(Qt.GlobalColor.transparent)
                from PyQt6.QtGui import QPainter, QPolygon
                from PyQt6.QtCore import QPoint
                painter = QPainter(result)
                painter.drawPixmap(0, 0, self._pixmap)
                
                # ve vong tron ban trong suot
                center_x = result.width() // 2
                center_y = result.height() // 2
                radius = 40
                painter.setBrush(QColor(0, 0, 0, 150))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(center_x - radius, center_y - radius, radius * 2, radius * 2)
                
                # ve hinh tam giac play
                painter.setBrush(QColor(255, 255, 255))
                triangle = QPolygon([
                    QPoint(center_x - 12, center_y - 20),
                    QPoint(center_x - 12, center_y + 20),
                    QPoint(center_x + 20, center_y)
                ])
                painter.drawPolygon(triangle)
                painter.end()
                
                super().setPixmap(result)
            else:
                super().setPixmap(self._pixmap)
    
    def mousePressEvent(self, event):
        self.clicked.emit()
        super().mousePressEvent(event)


class VideoPlayerWidget(QFrame):
    # trinh phat video hoan chinh voi thanh timeline
    
    def __init__(self, title="Video", parent=None):
        super().__init__(parent)
        self.setObjectName("preview")
        self.video_path = None
        self.cap = None
        self.timer = QTimer()
        self.timer.timeout.connect(self.next_frame)
        self.playing = False
        self.fps = 30
        self.total_frames = 0
        self.current_frame = 0
        self.slider_dragging = False
        self.was_playing = False
        
        self.setup_ui(title)
    
    def setup_ui(self, title):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(12, 12, 12, 12)
        
        # tieu de
        self.title_label = QLabel(title)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setStyleSheet("font-weight: bold; font-size: 15px;")
        layout.addWidget(self.title_label)
        
        # hien thi video (click duoc)
        self.video_label = ClickableVideoLabel("chua co video")
        self.video_label.setMinimumSize(460, 300)
        self.video_label.setStyleSheet("color: #8b949e;")
        self.video_label.clicked.connect(self.toggle_play)
        layout.addWidget(self.video_label, alignment=Qt.AlignmentFlag.AlignCenter)
        
        # container dieu khien
        controls = QWidget()
        controls_layout = QVBoxLayout(controls)
        controls_layout.setContentsMargins(0, 0, 0, 0)
        controls_layout.setSpacing(4)
        
        # thanh timeline
        self.timeline = QSlider(Qt.Orientation.Horizontal)
        self.timeline.setRange(0, 100)
        self.timeline.setValue(0)
        self.timeline.sliderPressed.connect(self.on_slider_pressed)
        self.timeline.sliderReleased.connect(self.on_slider_released)
        self.timeline.sliderMoved.connect(self.on_slider_moved)
        controls_layout.addWidget(self.timeline)
        
        # nhan thoi gian
        time_layout = QHBoxLayout()
        self.time_current = QLabel("0:00")
        self.time_current.setStyleSheet("color: #8b949e; font-size: 12px;")
        self.time_total = QLabel("/ 0:00")
        self.time_total.setStyleSheet("color: #8b949e; font-size: 12px;")
        time_layout.addWidget(self.time_current)
        time_layout.addWidget(self.time_total)
        time_layout.addStretch()
        
        # nut play/pause
        self.play_btn = QPushButton()
        self.play_btn.setIcon(get_icon(OutlineIcon.PLAYER_PLAY, 16))
        self.play_btn.setFixedSize(32, 32)
        self.play_btn.clicked.connect(self.toggle_play)
        time_layout.addWidget(self.play_btn)
        
        controls_layout.addLayout(time_layout)
        layout.addWidget(controls)
    
    def load_video(self, path):
        # load video va hien thi frame dau tien
        self.video_path = path
        self.stop()
        
        self.cap = cv2.VideoCapture(path)
        if self.cap.isOpened():
            self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
            self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = self.total_frames / self.fps
            
            self.timeline.setRange(0, self.total_frames - 1)
            self.timeline.setValue(0)
            self.time_total.setText(f"/ {self.format_time(duration)}")
            
            # hien thi frame dau tien voi icon play
            ret, frame = self.cap.read()
            if ret:
                self.display_frame(frame, show_play=True)
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self.current_frame = 0
    
    def display_frame(self, frame, show_play=False):
        # hien thi frame len label
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = frame_rgb.shape
        qimg = QImage(frame_rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qimg)
        scaled = pixmap.scaled(460, 300, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.video_label.set_video_frame(scaled, show_play)
    
    def toggle_play(self):
        if not self.video_path:
            return
        if self.playing:
            self.pause()
        else:
            self.play()
    
    def play(self):
        if self.cap and self.cap.isOpened():
            self.playing = True
            self.play_btn.setIcon(get_icon(OutlineIcon.PLAYER_PAUSE, 16))
            interval = int(1000 / self.fps)
            self.timer.start(interval)
    
    def pause(self):
        self.timer.stop()
        self.playing = False
        self.play_btn.setIcon(get_icon(OutlineIcon.PLAYER_PLAY, 16))
        # hien thi icon play overlay
        if self.cap and self.cap.isOpened():
            pos = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES))
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, pos - 1))
            ret, frame = self.cap.read()
            if ret:
                self.display_frame(frame, show_play=True)
    
    def stop(self):
        self.timer.stop()
        self.playing = False
        self.play_btn.setIcon(get_icon(OutlineIcon.PLAYER_PLAY, 16))
        if self.cap:
            self.cap.release()
            self.cap = None
    
    def next_frame(self):
        if self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                self.current_frame = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES))
                self.display_frame(frame, show_play=False)
                
                if not self.slider_dragging:
                    self.timeline.setValue(self.current_frame)
                    self.time_current.setText(self.format_time(self.current_frame / self.fps))
            else:
                # video ket thuc
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                self.pause()
    
    def on_slider_pressed(self):
        self.slider_dragging = True
        self.was_playing = self.playing
        if self.playing:
            self.timer.stop()
    
    def on_slider_released(self):
        self.slider_dragging = False
        if self.was_playing:
            self.timer.start(int(1000 / self.fps))
    
    def on_slider_moved(self, value):
        if self.cap and self.cap.isOpened():
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, value)
            ret, frame = self.cap.read()
            if ret:
                self.display_frame(frame, show_play=not self.playing)
            self.time_current.setText(self.format_time(value / self.fps))
    
    def format_time(self, seconds):
        mins = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{mins}:{secs:02d}"
    
    def clear(self):
        self.stop()
        self.video_label.setText("chua co video")
        self.video_label._pixmap = None
        self.timeline.setValue(0)
        self.time_current.setText("0:00")
        self.time_total.setText("/ 0:00")
