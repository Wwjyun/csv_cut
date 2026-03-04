import sys
import os
import math
import csv
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QSpinBox, QProgressBar, QTextEdit
)
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QIcon, QColor, QPalette

class SplitterWorker(QThread):
    progress = Signal(int)
    status = Signal(str)
    finished = Signal(bool, str)

    def __init__(self, input_file, num_parts):
        super().__init__()
        self.input_file = input_file
        self.num_parts = num_parts

    def run(self):
        try:
            if not os.path.exists(self.input_file):
                self.finished.emit(False, "檔案不存在")
                return

            file_size = os.path.getsize(self.input_file)
            self.status.emit(f"正在讀取檔案 ({file_size / 1024 / 1024:.2f} MB)...")

            with open(self.input_file, 'r', encoding='utf-8', errors='ignore') as f:
                reader = list(csv.reader(f))
                if not reader:
                    self.finished.emit(False, "檔案為空")
                    return
                
                header = reader[0]
                data = reader[1:]
                total_rows = len(data)
                
                if total_rows == 0:
                    self.finished.emit(False, "檔案中沒有數據(只有標題)")
                    return

                rows_per_part = math.ceil(total_rows / self.num_parts)
                base_name = os.path.splitext(os.path.basename(self.input_file))[0]
                output_dir = os.path.join(os.path.dirname(self.input_file), f"{base_name}_split")
                
                if not os.path.exists(output_dir):
                    os.makedirs(output_dir)

                for i in range(self.num_parts):
                    start_idx = i * rows_per_part
                    end_idx = min((i + 1) * rows_per_part, total_rows)
                    
                    if start_idx >= total_rows:
                        break
                        
                    part_data = data[start_idx:end_idx]
                    output_file = os.path.join(output_dir, f"{base_name}_part{i+1}.csv")
                    
                    with open(output_file, 'w', encoding='utf-8', newline='') as out_f:
                        writer = csv.writer(out_f)
                        writer.writerow(header)
                        writer.writerows(part_data)
                    
                    prog = int(((i + 1) / self.num_parts) * 100)
                    self.progress.emit(prog)
                    self.status.emit(f"已生成第 {i+1} 份: {os.path.basename(output_file)}")

                self.finished.emit(True, f"成功完成！檔案儲存在: {output_dir}")

        except Exception as e:
            self.finished.emit(False, f"發生錯誤: {str(e)}")

class ModernCSVWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        # Layouts
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)

        # Title
        title_label = QLabel("CSV 檔案分割工具")
        title_label.setFont(QFont("Microsoft JhengHei", 18, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #ffffff; margin-bottom: 10px;")
        layout.addWidget(title_label)

        # File Selection Area
        file_layout = QHBoxLayout()
        self.file_path_label = QLabel("尚未選擇檔案")
        self.file_path_label.setStyleSheet("""
            background-color: #2b2b2b;
            color: #aaaaaa;
            padding: 10px;
            border-radius: 5px;
            border: 1px solid #3d3d3d;
        """)
        self.select_btn = QPushButton("選擇檔案")
        self.select_btn.setFixedWidth(100)
        self.select_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2b88d8;
            }
        """)
        self.select_btn.clicked.connect(self.choose_file)
        file_layout.addWidget(self.file_path_label)
        file_layout.addWidget(self.select_btn)
        layout.addLayout(file_layout)

        # Split Configuration Area
        config_layout = QHBoxLayout()
        config_label = QLabel("要分割成幾份:")
        config_label.setStyleSheet("color: #eeeeee; font-size: 14px;")
        
        self.n_spinner = QSpinBox()
        self.n_spinner.setRange(2, 100)
        self.n_spinner.setValue(5)
        self.n_spinner.setStyleSheet("""
            QSpinBox {
                background-color: #2b2b2b;
                color: white;
                padding: 5px;
                border-radius: 5px;
                border: 1px solid #3d3d3d;
                min-width: 80px;
            }
        """)
        config_layout.addWidget(config_label)
        config_layout.addWidget(self.n_spinner)
        config_layout.addStretch()
        layout.addLayout(config_layout)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #3d3d3d;
                border-radius: 5px;
                text-align: center;
                background-color: #2b2b2b;
                color: white;
            }
            QProgressBar::chunk {
                background-color: #0078d4;
                border-radius: 4px;
            }
        """)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        # Log Area
        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setStyleSheet("""
            background-color: #1a1a1a;
            color: #00ff00;
            font-family: 'Consolas', monospace;
            border-radius: 5px;
            border: 1px solid #3d3d3d;
            padding: 5px;
        """)
        layout.addWidget(self.log_area)

        # Start Button
        self.start_btn = QPushButton("開始分割")
        self.start_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                padding: 15px;
                border-radius: 5px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #218838;
            }
            QPushButton:disabled {
                background-color: #6c757d;
            }
        """)
        self.start_btn.clicked.connect(self.start_splitting)
        layout.addWidget(self.start_btn)

        self.setLayout(layout)
        self.input_file = ""

    def choose_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "選擇 CSV 檔案", "", "CSV Files (*.csv)")
        if file_path:
            self.input_file = file_path
            self.file_path_label.setText(os.path.basename(file_path))
            self.log_area.append(f"已選取檔案: {file_path}")

    def start_splitting(self):
        if not self.input_file:
            self.log_area.append("錯誤: 請先選擇檔案。")
            return
        
        n = self.n_spinner.value()
        self.start_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        self.log_area.append("="*20)
        self.log_area.append(f"開始分割程序，目標份數: {n}")
        
        self.worker = SplitterWorker(self.input_file, n)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.status.connect(self.log_area.append)
        self.worker.finished.connect(self.on_finished)
        self.worker.start()

    def on_finished(self, success, message):
        self.start_btn.setEnabled(True)
        if success:
            self.log_area.append(message)
        else:
            self.log_area.append(f"錯誤: {message}")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Premium CSV Splitter")
        self.resize(500, 600)
        
        # Dark Theme Palette
        self.set_dark_theme()
        
        self.setCentralWidget(ModernCSVWidget())

    def set_dark_theme(self):
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor(32, 32, 32))
        palette.setColor(QPalette.WindowText, Qt.white)
        palette.setColor(QPalette.Base, QColor(25, 25, 25))
        palette.setColor(QPalette.AlternateBase, QColor(32, 32, 32))
        palette.setColor(QPalette.ToolTipBase, Qt.white)
        palette.setColor(QPalette.ToolTipText, Qt.white)
        palette.setColor(QPalette.Text, Qt.white)
        palette.setColor(QPalette.Button, QColor(32, 32, 32))
        palette.setColor(QPalette.ButtonText, Qt.white)
        palette.setColor(QPalette.BrightText, Qt.red)
        palette.setColor(QPalette.Link, QColor(42, 130, 218))
        palette.setColor(QPalette.Highlight, QColor(42, 130, 218))
        palette.setColor(QPalette.HighlightedText, Qt.black)
        self.setPalette(palette)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
