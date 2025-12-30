# chuong trinh nhan dien bien so xe
import sys
import os

# them duong dan src vao he thong
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from src.ui.main_window import MainWindow


def main():
    # khoi tao ung dung
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    # hien thi cua so chinh
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
