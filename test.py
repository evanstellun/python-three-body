import sys
import math
import random
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QPushButton, QLabel, QSlider, QFrame)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QFont, QRadialGradient, QPalette


class SimpleCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(400, 400)
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor(0, 0, 0))
        
        # Draw a simple circle
        painter.setBrush(QBrush(QColor(0, 204, 255)))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(200, 200, 50, 50)


class SimpleWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Test")
        self.resize(800, 600)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        # Quote bar
        quote = QLabel('"给岁月以文明，而不是给文明以岁月"')
        quote.setFixedHeight(60)
        quote.setAlignment(Qt.AlignCenter)
        quote.setStyleSheet("""
            QLabel {
                background: rgba(0, 0, 0, 0.7);
                color: #00ccff;
                font-size: 16px;
                font-family: 'Courier New', monospace;
                border-bottom: 1px solid #333;
            }
        """)
        layout.addWidget(quote)
        
        # Canvas
        canvas = SimpleCanvas()
        layout.addWidget(canvas, 1)
        
        # Controls
        controls = QFrame()
        controls.setFixedHeight(100)
        controls.setStyleSheet("""
            QFrame {
                background: rgba(15, 23, 42, 0.95);
                border-top: 1px solid rgba(0, 204, 255, 0.5);
            }
        """)
        btn_layout = QHBoxLayout(controls)
        
        btn = QPushButton("Test")
        btn.setStyleSheet("""
            QPushButton {
                padding: 12px 15px;
                background: linear-gradient(145deg, #0f172a, #1e293b);
                border: 1px solid rgba(0, 204, 255, 0.5);
                border-radius: 5px;
                color: #00ccff;
                font-size: 14px;
            }
            QPushButton:hover {
                background: linear-gradient(145deg, #1e293b, #334155);
            }
        """)
        btn_layout.addWidget(btn)
        
        layout.addWidget(controls)
        
        # Set palette
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor(0, 0, 0))
        palette.setColor(QPalette.WindowText, Qt.white)
        QApplication.setPalette(palette)


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    window = SimpleWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
