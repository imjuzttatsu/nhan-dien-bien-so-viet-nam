# file css style cho ung dung

def get_stylesheet():
    return """
        QMainWindow { background-color: #0d1117; }
        QWidget { font-family: 'Segoe UI', sans-serif; font-size: 14px; color: #c9d1d9; }
        QLabel { color: #c9d1d9; }
        QLabel#title { font-size: 28px; font-weight: bold; color: #ffffff; }
        QLabel#subtitle { font-size: 13px; color: #8b949e; }
        
        QPushButton {
            background-color: #21262d;
            color: #c9d1d9;
            border: 1px solid #30363d;
            border-radius: 8px;
            padding: 12px 24px;
            font-size: 14px;
            font-weight: 600;
        }
        QPushButton:hover { background-color: #30363d; border-color: #8b949e; }
        QPushButton:pressed { background-color: #484f58; }
        QPushButton#primary { background-color: #238636; border-color: #2ea043; color: white; }
        QPushButton#primary:hover { background-color: #2ea043; }
        QPushButton#danger { background-color: #da3633; border-color: #f85149; color: white; }
        QPushButton#danger:hover { background-color: #f85149; }
        
        QGroupBox {
            border: 1px solid #30363d;
            border-radius: 10px;
            margin-top: 12px;
            padding: 16px;
            background-color: #161b22;
            font-weight: bold;
        }
        QGroupBox::title { padding: 0 8px; color: #ffffff; }
        
        QComboBox {
            background-color: #21262d;
            border: 1px solid #30363d;
            border-radius: 6px;
            padding: 10px 14px;
            color: #c9d1d9;
            font-size: 14px;
        }
        QComboBox:hover { border-color: #8b949e; }
        QComboBox::drop-down { border: none; width: 30px; }
        QComboBox::down-arrow { image: none; }
        
        QSlider::groove:horizontal { height: 8px; background: #21262d; border-radius: 4px; }
        QSlider::handle:horizontal { background: #238636; width: 20px; margin: -6px 0; border-radius: 10px; }
        QSlider::sub-page:horizontal { background: #238636; border-radius: 4px; }
        
        QTabWidget::pane { border: 1px solid #30363d; border-radius: 10px; background-color: #161b22; }
        QTabBar::tab {
            background-color: #21262d;
            color: #8b949e;
            padding: 14px 28px;
            margin-right: 4px;
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
            font-size: 14px;
            font-weight: 600;
        }
        QTabBar::tab:selected { background-color: #161b22; color: #ffffff; }
        QTabBar::tab:hover { color: #ffffff; }
        
        QProgressBar {
            border: none;
            border-radius: 6px;
            text-align: center;
            background-color: #21262d;
            color: white;
            font-weight: bold;
        }
        QProgressBar::chunk { background-color: #238636; border-radius: 6px; }
        
        QFrame#preview {
            background-color: #0d1117;
            border: 2px dashed #30363d;
            border-radius: 12px;
        }
        
        QFrame#sidebar { background-color: #161b22; border-radius: 12px; }
        
        QLineEdit {
            background-color: #21262d;
            border: 1px solid #30363d;
            border-radius: 6px;
            padding: 10px;
            color: white;
        }
    """
