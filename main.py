import sys
import os
import random
import math
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QPushButton, QLabel, QSlider, 
                               QTableWidget, QTableWidgetItem, QHeaderView, QDialog,
                               QFileDialog, QMessageBox, QFrame)
from PyQt5.QtCore import Qt, QTimer, QPoint, QPointF, QRectF
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QFont, QRadialGradient, QLinearGradient, QPolygonF, QPalette
import numpy as np

from physics import PhysicsEngine, CelestialBody, Vector3
from civilization import Civilization, CivilizationStage, DestructionType
from quotes import QUOTES


class SimulationCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.physics = PhysicsEngine()
        self.rotation_x = 0.0
        self.rotation_y = 0.0
        self.scale = 1.0
        self.offset_x = 0.0
        self.offset_y = 0.0
        self.last_mouse_pos = None
        self.selected_body = None
        self.focused_body = None
        self.setMouseTracking(True)
        
    def project_3d(self, x, y, z):
        # Apply focus offset
        if self.focused_body:
            x -= self.focused_body.position.x
            y -= self.focused_body.position.y
            z -= self.focused_body.position.z
        
        # Apply rotations
        cos_x = math.cos(self.rotation_x)
        sin_x = math.sin(self.rotation_x)
        cos_y = math.cos(self.rotation_y)
        sin_y = math.sin(self.rotation_y)
        
        # Rotate around Y axis
        x1 = x * cos_y - z * sin_y
        z1 = x * sin_y + z * cos_y
        
        # Rotate around X axis
        y2 = y * cos_x - z1 * sin_x
        z2 = y * sin_x + z1 * cos_x
        
        # Apply scale and offset
        proj_x = x1 * self.scale + self.width() / 2 + self.offset_x
        proj_y = y2 * self.scale + self.height() / 2 + self.offset_y
        
        # Size factor based on z depth
        size_factor = max(0.1, 1 - z2 / 1000)
        
        return proj_x, proj_y, z2, size_factor
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Fill background
        painter.fillRect(self.rect(), QColor(0, 0, 0))
        
        # Draw grid
        self.draw_grid(painter)
        
        # Draw trails (sorted by z-depth)
        trails_with_depth = []
        for body in self.physics.bodies:
            if len(body.trail) >= 2:
                avg_z = sum(p.z for p in body.trail) / len(body.trail)
                trails_with_depth.append((body, avg_z))
        
        trails_with_depth.sort(key=lambda x: -x[1])
        for body, _ in trails_with_depth:
            self.draw_trail(painter, body)
        
        # Draw bodies (sorted by z-depth)
        bodies_with_depth = []
        for body in self.physics.bodies:
            _, _, z, _ = self.project_3d(body.position.x, body.position.y, body.position.z)
            bodies_with_depth.append((body, z))
        
        bodies_with_depth.sort(key=lambda x: -x[1])
        for body, _ in bodies_with_depth:
            self.draw_body(painter, body)
    
    def draw_grid(self, painter):
        grid_step = 100
        center_x = -self.offset_x / self.scale if self.scale != 0 else 0
        center_y = -self.offset_y / self.scale if self.scale != 0 else 0
        view_width = self.width() / self.scale if self.scale != 0 else self.width()
        view_height = self.height() / self.scale if self.scale != 0 else self.height()
        
        start_x = math.floor((center_x - view_width / 2) / grid_step) * grid_step
        end_x = math.ceil((center_x + view_width / 2) / grid_step) * grid_step
        start_y = math.floor((center_y - view_height / 2) / grid_step) * grid_step
        end_y = math.ceil((center_y + view_height / 2) / grid_step) * grid_step
        start_z = math.floor((-view_height / 2) / grid_step) * grid_step
        end_z = math.ceil((view_height / 2) / grid_step) * grid_step
        
        # XY plane (z=0)
        for x in range(start_x, end_x + grid_step, grid_step):
            p1 = self.project_3d(x, start_y, 0)
            p2 = self.project_3d(x, end_y, 0)
            dist_factor = abs(x - center_x) / (view_width / 2) if view_width != 0 else 0
            alpha = max(0.05, 0.3 - dist_factor * 0.25)
            pen = QPen(QColor(255, 255, 255, int(alpha * 255)))
            pen.setWidth(1)
            painter.setPen(pen)
            painter.drawLine(QPointF(p1[0], p1[1]), QPointF(p2[0], p2[1]))
        
        for y in range(start_y, end_y + grid_step, grid_step):
            p1 = self.project_3d(start_x, y, 0)
            p2 = self.project_3d(end_x, y, 0)
            dist_factor = abs(y - center_y) / (view_height / 2) if view_height != 0 else 0
            alpha = max(0.05, 0.3 - dist_factor * 0.25)
            pen = QPen(QColor(255, 255, 255, int(alpha * 255)))
            pen.setWidth(1)
            painter.setPen(pen)
            painter.drawLine(QPointF(p1[0], p1[1]), QPointF(p2[0], p2[1]))
        
        # XZ plane (y=0)
        for x in range(start_x, end_x + grid_step, grid_step):
            p1 = self.project_3d(x, 0, start_z)
            p2 = self.project_3d(x, 0, end_z)
            dist_factor = abs(x - center_x) / (view_width / 2) if view_width != 0 else 0
            alpha = max(0.05, 0.3 - dist_factor * 0.25)
            pen = QPen(QColor(255, 255, 255, int(alpha * 255)))
            pen.setWidth(1)
            painter.setPen(pen)
            painter.drawLine(QPointF(p1[0], p1[1]), QPointF(p2[0], p2[1]))
        
        for z in range(start_z, end_z + grid_step, grid_step):
            p1 = self.project_3d(start_x, 0, z)
            p2 = self.project_3d(end_x, 0, z)
            dist_factor = abs(z) / (view_height / 2) if view_height != 0 else 0
            alpha = max(0.05, 0.3 - dist_factor * 0.25)
            pen = QPen(QColor(255, 255, 255, int(alpha * 255)))
            pen.setWidth(1)
            painter.setPen(pen)
            painter.drawLine(QPointF(p1[0], p1[1]), QPointF(p2[0], p2[1]))
        
        # YZ plane (x=0)
        for y in range(start_y, end_y + grid_step, grid_step):
            p1 = self.project_3d(0, y, start_z)
            p2 = self.project_3d(0, y, end_z)
            dist_factor = abs(y - center_y) / (view_height / 2) if view_height != 0 else 0
            alpha = max(0.05, 0.3 - dist_factor * 0.25)
            pen = QPen(QColor(255, 255, 255, int(alpha * 255)))
            pen.setWidth(1)
            painter.setPen(pen)
            painter.drawLine(QPointF(p1[0], p1[1]), QPointF(p2[0], p2[1]))
        
        for z in range(start_z, end_z + grid_step, grid_step):
            p1 = self.project_3d(0, start_y, z)
            p2 = self.project_3d(0, end_y, z)
            dist_factor = abs(z) / (view_height / 2) if view_height != 0 else 0
            alpha = max(0.05, 0.3 - dist_factor * 0.25)
            pen = QPen(QColor(255, 255, 255, int(alpha * 255)))
            pen.setWidth(1)
            painter.setPen(pen)
            painter.drawLine(QPointF(p1[0], p1[1]), QPointF(p2[0], p2[1]))
    
    def draw_trail(self, painter, body):
        if len(body.trail) < 2:
            return
        
        for i in range(len(body.trail) - 1):
            p1 = self.project_3d(body.trail[i].x, body.trail[i].y, body.trail[i].z)
            p2 = self.project_3d(body.trail[i+1].x, body.trail[i+1].y, body.trail[i+1].z)
            
            alpha = 0.1 + 0.2 * (i / len(body.trail))
            color = QColor(
                int(body.color[0] * 255),
                int(body.color[1] * 255),
                int(body.color[2] * 255),
                int(alpha * 255)
            )
            pen = QPen(color)
            line_width = max(1, 3 * (i / len(body.trail)))
            pen.setWidthF(line_width)
            painter.setPen(pen)
            painter.drawLine(QPointF(p1[0], p1[1]), QPointF(p2[0], p2[1]))
    
    def draw_body(self, painter, body):
        x, y, _, size_factor = self.project_3d(body.position.x, body.position.y, body.position.z)
        radius = body.radius * self.scale * size_factor
        
        if body.is_star:
            # Draw glow
            glow_sizes = [3, 2, 1.5]
            alphas = [0.1, 0.2, 0.3]
            for i, (glow_scale, alpha) in enumerate(zip(glow_sizes, alphas)):
                glow_radius = radius * glow_scale
                gradient = QRadialGradient(QPointF(x, y), glow_radius)
                gradient.setColorAt(0, QColor(
                    int(body.color[0] * 255),
                    int(body.color[1] * 255),
                    int(body.color[2] * 255),
                    int(alpha * 255)
                ))
                gradient.setColorAt(1, QColor(0, 0, 0, 0))
                painter.setBrush(QBrush(gradient))
                painter.setPen(Qt.NoPen)
                painter.drawEllipse(QPointF(x, y), glow_radius, glow_radius)
        
        # Draw main body
        color = QColor(
            int(body.color[0] * 255),
            int(body.color[1] * 255),
            int(body.color[2] * 255)
        )
        
        if body == self.selected_body:
            color = QColor(255, 255, 0)
        
        gradient = QRadialGradient(QPointF(x, y), radius)
        gradient.setColorAt(0, color.lighter(150))
        gradient.setColorAt(1, color.darker(150))
        
        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(x, y), radius, radius)
        
        # Draw label
        font = QFont("Segoe UI", 10, QFont.Bold)
        painter.setFont(font)
        painter.setPen(QColor(255, 255, 255, 200))
        painter.drawText(QPointF(x + radius + 5, y - radius - 5), body.name)
    
    def mousePressEvent(self, event):
        self.last_mouse_pos = event.pos()
    
    def mouseMoveEvent(self, event):
        if self.last_mouse_pos and event.buttons() & Qt.LeftButton:
            dx = event.x() - self.last_mouse_pos.x()
            dy = event.y() - self.last_mouse_pos.y()
            self.rotation_y += dx * 0.01
            self.rotation_x += dy * 0.01
            self.last_mouse_pos = event.pos()
            self.update()
    
    def mouseReleaseEvent(self, event):
        self.last_mouse_pos = None
    
    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta > 0:
            self.scale *= 1.1
        else:
            self.scale /= 1.1
        self.scale = max(0.1, min(10.0, self.scale))
        self.update()


class HistoryDialog(QDialog):
    def __init__(self, civilization, parent=None):
        super().__init__(parent)
        self.civilization = civilization
        self.setWindowTitle("三体文明历程")
        self.resize(800, 600)
        self.setStyleSheet("""
            QDialog {
                background-color: rgba(0, 0, 0, 0.95);
                border: 1px solid #00ccff;
            }
        """)
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        title = QLabel("三体文明历程")
        title.setStyleSheet("color: #00ccff; font-size: 20px; padding: 10px; border-bottom: 1px solid #333;")
        layout.addWidget(title)
        
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["文明编号", "文明结局", "存在时间", "文明发展状态"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: transparent;
                color: #ccc;
                gridline-color: #333;
            }
            QHeaderView::section {
                background-color: rgba(0, 50, 100, 0.5);
                color: #00ccff;
                padding: 5px;
                border: none;
            }
            QTableWidget::item {
                padding: 8px;
            }
            QTableWidget::item:hover {
                background-color: rgba(0, 204, 255, 0.1);
            }
        """)
        self.populate_table()
        layout.addWidget(self.table)
        
        clear_btn = QPushButton("清除文明历史记录")
        clear_btn.setStyleSheet("""
            QPushButton {
                padding: 10px 20px;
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
        clear_btn.clicked.connect(self.clear_history)
        layout.addWidget(clear_btn)
        
        self.setLayout(layout)
    
    def populate_table(self):
        self.table.setRowCount(len(self.civilization.records))
        for row, record in enumerate(self.civilization.records):
            self.table.setItem(row, 0, QTableWidgetItem(str(record.id)))
            self.table.setItem(row, 1, QTableWidgetItem(record.destruction_type.value))
            self.table.setItem(row, 2, QTableWidgetItem(f"{record.duration:.2f}"))
            self.table.setItem(row, 3, QTableWidgetItem(record.final_stage.value))
    
    def clear_history(self):
        reply = QMessageBox.question(self, "确认", "确定要清除所有文明历史记录吗？",
                                    QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.civilization.records = []
            self.civilization.id = 1
            self.populate_table()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("三体文明模拟器 - Python版")
        self.resize(1200, 800)
        
        self.physics = PhysicsEngine()
        self.civilization = Civilization()
        self.speed_factor = 1.0
        self.is_paused = False
        self.current_quote = ""
        self.quote_timer = 0
        self.controls_collapsed = False
        self.destruction_message = None
        self.destruction_message_timer = 0
        
        self.history_file = os.path.join(os.path.dirname(__file__), "civilization_history.json")
        self.civilization.load_records(self.history_file)
        
        self.init_ui()
        self.randomize_system()
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_simulation)
        self.timer.start(16)
    
    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Quote bar at top
        self.quote_bar = QLabel()
        self.quote_bar.setFixedHeight(60)
        self.quote_bar.setAlignment(Qt.AlignCenter)
        self.quote_bar.setStyleSheet("""
            QLabel {
                background: rgba(0, 0, 0, 0.7);
                color: #00ccff;
                font-size: 16px;
                font-family: 'Courier New', monospace;
                border-bottom: 1px solid #333;
            }
        """)
        main_layout.addWidget(self.quote_bar)
        
        # Canvas container
        canvas_container = QWidget()
        canvas_layout = QVBoxLayout(canvas_container)
        canvas_layout.setContentsMargins(0, 0, 0, 0)
        canvas_layout.setSpacing(0)
        
        self.canvas = SimulationCanvas()
        self.canvas.physics = self.physics
        canvas_layout.addWidget(self.canvas, 1)
        
        # Destruction message area
        self.destruction_msg_label = QLabel()
        self.destruction_msg_label.setAlignment(Qt.AlignCenter)
        self.destruction_msg_label.setWordWrap(True)
        self.destruction_msg_label.setFixedHeight(100)
        self.destruction_msg_label.setStyleSheet("""
            QLabel {
                background: linear-gradient(90deg, transparent, rgba(255, 50, 50, 0.3), transparent);
                color: #ff6666;
                font-size: 20px;
                font-family: 'Courier New', monospace;
                padding: 20px;
            }
        """)
        self.destruction_msg_label.hide()
        canvas_layout.addWidget(self.destruction_msg_label)
        
        main_layout.addWidget(canvas_container, 1)
        
        # Info panel (top-right) - parented to main window instead of canvas
        self.info_panel = QFrame(self)
        self.info_panel.setStyleSheet("""
            QFrame {
                background: linear-gradient(135deg, rgba(10, 25, 47, 0.9), rgba(15, 30, 60, 0.85));
                border: 1px solid rgba(0, 204, 255, 0.5);
                border-radius: 5px;
                color: #e0f7ff;
                padding: 15px;
            }
        """)
        info_layout = QVBoxLayout(self.info_panel)
        info_layout.setContentsMargins(15, 15, 15, 15)
        
        info_title = QLabel("操作说明")
        info_title.setStyleSheet("color: #00ccff; font-size: 16px; border-bottom: 1px solid #333; padding-bottom: 5px;")
        info_layout.addWidget(info_title)
        
        self.info_content = QLabel()
        self.info_content.setStyleSheet("color: #e0f7ff;")
        info_layout.addWidget(self.info_content)
        
        # Control panel at bottom
        self.controls_container = QFrame()
        self.controls_container.setFixedHeight(250)
        self.controls_container.setStyleSheet("""
            QFrame {
                background: linear-gradient(180deg, rgba(15, 23, 42, 0.95), rgba(10, 18, 35, 0.95));
                border-top: 1px solid rgba(0, 204, 255, 0.5);
            }
        """)
        controls_layout = QVBoxLayout(self.controls_container)
        controls_layout.setContentsMargins(15, 15, 15, 15)
        
        # Buttons
        btn_row1 = QHBoxLayout()
        btn_style = """
            QPushButton {
                padding: 12px 15px;
                background: linear-gradient(145deg, #0f172a, #1e293b);
                border: 1px solid rgba(0, 204, 255, 0.5);
                border-radius: 5px;
                color: #00ccff;
                font-size: 14px;
                font-family: 'Courier New', monospace;
            }
            QPushButton:hover {
                background: linear-gradient(145deg, #1e293b, #334155);
            }
        """
        
        self.random_btn = QPushButton("重开一局")
        self.random_btn.setStyleSheet(btn_style)
        self.random_btn.clicked.connect(self.randomize_system)
        btn_row1.addWidget(self.random_btn)
        
        self.reset_btn = QPushButton("重新模拟")
        self.reset_btn.setStyleSheet(btn_style)
        self.reset_btn.clicked.connect(self.reset_simulation)
        btn_row1.addWidget(self.reset_btn)
        
        self.pause_btn = QPushButton("暂停")
        self.pause_btn.setStyleSheet(btn_style)
        self.pause_btn.clicked.connect(self.toggle_pause)
        btn_row1.addWidget(self.pause_btn)
        
        self.history_btn = QPushButton("文明历程")
        self.history_btn.setStyleSheet(btn_style)
        self.history_btn.clicked.connect(self.show_history)
        btn_row1.addWidget(self.history_btn)
        
        self.export_btn = QPushButton("导出")
        self.export_btn.setStyleSheet(btn_style)
        self.export_btn.clicked.connect(self.export_params)
        btn_row1.addWidget(self.export_btn)
        
        self.import_btn = QPushButton("导入")
        self.import_btn.setStyleSheet(btn_style)
        self.import_btn.clicked.connect(self.import_params)
        btn_row1.addWidget(self.import_btn)
        
        controls_layout.addLayout(btn_row1)
        
        # Speed control
        speed_layout = QHBoxLayout()
        speed_label = QLabel("模拟速度:")
        speed_label.setStyleSheet("color: #00ccff;")
        speed_layout.addWidget(speed_label)
        
        speed_scale_layout = QHBoxLayout()
        speed_min = QLabel("0.1x")
        speed_min.setStyleSheet("color: #00ccff;")
        speed_scale_layout.addWidget(speed_min)
        speed_scale_layout.addStretch()
        speed_mid = QLabel("100x")
        speed_mid.setStyleSheet("color: #00ccff;")
        speed_scale_layout.addWidget(speed_mid)
        speed_scale_layout.addStretch()
        speed_max = QLabel("300x")
        speed_max.setStyleSheet("color: #00ccff;")
        speed_scale_layout.addWidget(speed_max)
        
        speed_wrapper = QVBoxLayout()
        speed_wrapper.addLayout(speed_scale_layout)
        
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setMinimum(1)
        self.speed_slider.setMaximum(3000)
        self.speed_slider.setValue(100)
        self.speed_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 6px;
                background: #1a1a1a;
                border-radius: 3px;
                border: 1px solid #00ccff;
            }
            QSlider::handle:horizontal {
                width: 20px;
                height: 20px;
                background: radial-gradient(circle at 30% 30%, rgba(255,255,255,0.9), rgba(0,204,255,0.6));
                border-radius: 10px;
                border: 1px solid rgba(0, 204, 255, 0.8);
                margin: -7px 0;
            }
        """)
        self.speed_slider.valueChanged.connect(self.update_speed)
        speed_wrapper.addWidget(self.speed_slider)
        speed_layout.addLayout(speed_wrapper, 1)
        
        self.speed_label = QLabel("1.0x")
        self.speed_label.setStyleSheet("color: #00ccff; font-family: 'Courier New', monospace; min-width: 50px;")
        speed_layout.addWidget(self.speed_label)
        
        controls_layout.addLayout(speed_layout)
        
        # Copyright
        copyright_label = QLabel('Designed & built by <a href="https://github.com/evanstellun" style="color:#00ccff;">Evanstellun</a>，All Rights Reserved.<br/>Python port by AI Assistant')
        copyright_label.setStyleSheet("color: rgba(255, 255, 255, 0.7); font-size: 12px; text-align: center; padding-top: 10px; border-top: 1px solid rgba(0, 204, 255, 0.2);")
        copyright_label.setOpenExternalLinks(True)
        copyright_label.setAlignment(Qt.AlignCenter)
        controls_layout.addWidget(copyright_label)
        
        main_layout.addWidget(self.controls_container)
        
        self.set_dark_theme()
        self.change_quote()
        self.update_info()
    
    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'info_panel'):
            self.info_panel.move(self.width() - 320, 70)
            self.info_panel.resize(300, 200)
    
    def set_dark_theme(self):
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor(0, 0, 0))
        palette.setColor(QPalette.WindowText, Qt.white)
        palette.setColor(QPalette.Base, QColor(10, 10, 10))
        palette.setColor(QPalette.AlternateBase, QColor(20, 20, 20))
        palette.setColor(QPalette.Text, Qt.white)
        palette.setColor(QPalette.Button, QColor(30, 30, 30))
        palette.setColor(QPalette.ButtonText, Qt.white)
        QApplication.setPalette(palette)
    
    def change_quote(self):
        self.current_quote = random.choice(QUOTES)
        self.quote_bar.setText(f'"{self.current_quote}"')
    
    def randomize_system(self):
        self.physics.randomize_system()
        self.reset_simulation()
        self.change_quote()
    
    def reset_simulation(self):
        self.physics.reset()
        self.civilization.rebirth(self.physics.time)
        self.canvas.update()
    
    def toggle_pause(self):
        self.is_paused = not self.is_paused
        self.pause_btn.setText("继续" if self.is_paused else "暂停")
    
    def update_speed(self):
        self.speed_factor = self.speed_slider.value() / 100.0
        self.speed_label.setText(f"{self.speed_factor:.1f}x")
    
    def show_history(self):
        dialog = HistoryDialog(self.civilization, self)
        dialog.exec_()
    
    def export_params(self):
        filename, _ = QFileDialog.getSaveFileName(self, "导出参数", "", "JSON Files (*.json)")
        if filename:
            import json
            data = {
                'time': self.physics.time,
                'bodies': []
            }
            for body in self.physics.bodies:
                data['bodies'].append({
                    'name': body.name,
                    'mass': body.mass,
                    'position': (body.position.x, body.position.y, body.position.z),
                    'velocity': (body.velocity.x, body.velocity.y, body.velocity.z),
                    'radius': body.radius,
                    'color': body.color,
                    'is_star': body.is_star
                })
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
    
    def import_params(self):
        filename, _ = QFileDialog.getOpenFileName(self, "导入参数", "", "JSON Files (*.json)")
        if filename:
            import json
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.physics.bodies = []
            for body_data in data['bodies']:
                body = CelestialBody(
                    name=body_data['name'],
                    mass=body_data['mass'],
                    position=Vector3(*body_data['position']),
                    velocity=Vector3(*body_data['velocity']),
                    radius=body_data['radius'],
                    color=tuple(body_data['color']),
                    is_star=body_data['is_star']
                )
                self.physics.add_body(body)
            
            self.physics.time = data.get('time', 0)
            self.civilization.rebirth(self.physics.time)
    
    def update_simulation(self):
        if not self.is_paused:
            dt = 0.016 * self.speed_factor
            
            self.physics.update(dt)
            
            if self.civilization.is_alive:
                temperature = self.physics.calculate_planet_temperature()
                record = self.civilization.update(dt, temperature, self.physics.time)
                
                if record:
                    # 显示文明终结消息（非阻塞）
                    self.destruction_message = record.description
                    self.destruction_msg_label.setText(record.description)
                    self.destruction_msg_label.show()
                    self.destruction_message_timer = 0
                    
                    self.civilization.save_records(self.history_file)
                    
                    # 2秒后重生
                    def rebirth():
                        self.civilization.rebirth(self.physics.time)
                        self.destruction_msg_label.hide()
                        self.destruction_message = None
                    
                    QTimer.singleShot(3000, rebirth)
            
            # 隐藏消息的计时器
            if self.destruction_message is not None:
                self.destruction_message_timer += dt
                if self.destruction_message_timer > 3:
                    pass  # 由singleShot处理
            
            self.update_info()
            
            self.quote_timer += dt
            if self.quote_timer > 30:
                self.quote_timer = 0
                self.change_quote()
        
        self.canvas.update()
    
    def update_info(self):
        temperature = self.physics.calculate_planet_temperature()
        
        info_text = "<p>单指拖拽: 旋转视角</p>"
        info_text += "<p>鼠标滚轮: 缩放</p>"
        info_text += f"<p>天体数量: {len(self.physics.bodies)}</p>"
        info_text += f"<p>时间: {self.physics.time:.2f}</p>"
        info_text += f"<p>行星P表面温度: {temperature:.1f} °C</p>"
        
        self.info_content.setText(info_text)


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
