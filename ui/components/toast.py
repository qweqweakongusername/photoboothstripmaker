from PyQt6.QtWidgets import QWidget, QLabel, QHBoxLayout, QGraphicsOpacityEffect
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QColor

class ToastNotification(QWidget):
    """A sleek floating status toast notification for actions and confirmations."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.SubWindow | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(16, 8, 16, 8)

        self.label = QLabel("")
        self.label.setStyleSheet("""
            QLabel {
                background-color: #1E293B;
                color: #F8FAFC;
                border: 1px solid #38BDF8;
                border-radius: 20px;
                padding: 8px 18px;
                font-size: 13px;
                font-weight: 600;
            }
        """)
        self.layout.addWidget(self.label)

        self.opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity_effect)
        self.opacity_effect.setOpacity(0.0)

        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self._fade_out)

        self.anim = None
        self.hide()

    def show_message(self, message: str, is_error: bool = False, duration_ms: int = 3000):
        if is_error:
            self.label.setStyleSheet("""
                QLabel {
                    background-color: #450A0A;
                    color: #FCA5A5;
                    border: 1px solid #EF4444;
                    border-radius: 20px;
                    padding: 8px 18px;
                    font-size: 13px;
                    font-weight: 600;
                }
            """)
        else:
            self.label.setStyleSheet("""
                QLabel {
                    background-color: #064E3B;
                    color: #A7F3D0;
                    border: 1px solid #10B981;
                    border-radius: 20px;
                    padding: 8px 18px;
                    font-size: 13px;
                    font-weight: 600;
                }
            """)

        self.label.setText(message)
        self.adjustSize()

        if self.parent():
            parent_rect = self.parent().rect()
            x = (parent_rect.width() - self.width()) // 2
            y = parent_rect.height() - self.height() - 40
            self.move(x, y)

        self.show()
        self.raise_()

        # Fade in
        self.anim = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.anim.setDuration(250)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.start()

        self.hide_timer.start(duration_ms)

    def _fade_out(self):
        self.anim = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.anim.setDuration(300)
        self.anim.setStartValue(1.0)
        self.anim.setEndValue(0.0)
        self.anim.finished.connect(self.hide)
        self.anim.start()
