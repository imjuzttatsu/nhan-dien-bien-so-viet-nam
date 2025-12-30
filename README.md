# Nhận Dạng Biển Số Xe Việt Nam

Hệ thống nhận dạng biển số xe Việt Nam sử dụng YOLOv5 kết hợp với tracking DeepSort, bao gồm:
1. Phát hiện phương tiện (Vehicle Detection)
2. Phát hiện biển số (License Plate Detection)
3. Nhận dạng ký tự (OCR)

## Demo
![Demo](evidence/test_6.gif)

## Yêu cầu

- Python 3.10
- Windows 10/11

## Cài đặt

**Cách 1:** Chạy file `install.bat`

**Cách 2:** Gõ lệnh:
```bash
pip install -r requirements.txt
```

## Sử dụng

**Cách 1:** Chạy file `run_app_native.bat`

**Cách 2:** Gõ lệnh:
```bash
python app_native.py
```

## Tính năng
- Nhận dạng biển số từ ảnh, video
- Camera trực tiếp (Webcam/IP Camera)
- Ngưỡng tin cậy tùy chỉnh
- Video player tích hợp

## Data & Tài Nguyên

- **Nguồn:** [Mì AI](https://miai.vn/) và tự thu thập
- **Dataset OCR:** [Tải xuống](https://drive.google.com/file/d/14ccB9TBWgsdRF8-qn5X6kpFpMD6K547I/view?usp=sharing)
- **Dataset Plate Detection:** [Tải xuống](https://drive.google.com/file/d/1hjSV6SU3SKFCKgm_mZQGb9a5_q1yU5j6/view?usp=sharing)

## Kết Quả Huấn Luyện

### 1. Phát Hiện Biển Số (Local YOLOv5)
| Confusion Matrix | F1 Curve | Training Loss |
|:---:|:---:|:---:|
| ![CM Plate](evidence/confusion_matrix_LP_detector.png) | ![F1 Plate](evidence/F1_curve_LP_detector.png) | ![Loss Plate](evidence/training_loss_LP_detector.png) |

### 2. Nhận Dạng Ký Tự (OCR)
| Confusion Matrix | F1 Curve | Training Loss |
|:---:|:---:|:---:|
| ![CM OCR](evidence/confusion_matrix_OCR.png) | ![F1 OCR](evidence/F1_curve_OCR.png) | ![Loss OCR](evidence/training_loss_OCR.png) |
