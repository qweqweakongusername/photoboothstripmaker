# Modern Dark Studio QSS Stylesheet

DARK_THEME_QSS = """
/* =========================================================
   GLOBAL APPLICATION STYLING
   ========================================================= */
QMainWindow, QWidget {
    background-color: #0B0F19;
    color: #F1F5F9;
    font-family: "Segoe UI", "Inter", -apple-system, sans-serif;
    font-size: 13px;
}

/* =========================================================
   TAB WIDGET (Modern Flat Pills)
   ========================================================= */
QTabWidget::pane {
    border: 1px solid #1E293B;
    background-color: #0F172A;
    border-radius: 8px;
    margin-top: -1px;
}

QTabBar::tab {
    background-color: #1E293B;
    color: #94A3B8;
    padding: 10px 24px;
    margin-right: 4px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    font-size: 13px;
    font-weight: 600;
    border: 1px solid transparent;
    border-bottom: none;
    min-width: 140px;
}

QTabBar::tab:hover {
    background-color: #334155;
    color: #F8FAFC;
}

QTabBar::tab:selected {
    background-color: #0F172A;
    color: #38BDF8;
    border: 1px solid #1E293B;
    border-bottom: 2px solid #38BDF8;
}

/* =========================================================
   CARDS & CONTAINERS
   ========================================================= */
QFrame.card {
    background-color: #131D31;
    border: 1px solid #1E2E4A;
    border-radius: 10px;
    padding: 12px;
}

QFrame.card-highlight {
    background-color: #131D31;
    border: 1px solid #38BDF8;
    border-radius: 10px;
    padding: 12px;
}

QGroupBox {
    background-color: #131D31;
    border: 1px solid #1E2E4A;
    border-radius: 8px;
    margin-top: 14px;
    padding-top: 18px;
    font-size: 12px;
    font-weight: 700;
    color: #94A3B8;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    background-color: #131D31;
    color: #38BDF8;
}

/* =========================================================
   BUTTONS
   ========================================================= */
QPushButton {
    background-color: #1E293B;
    color: #F1F5F9;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 8px 16px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #2D3D58;
    border-color: #475569;
    color: #FFFFFF;
}

QPushButton:pressed {
    background-color: #111A2C;
}

QPushButton:disabled {
    background-color: #161F30;
    color: #475569;
    border-color: #1E293B;
}

/* Primary Action Button (Vibrant Indigo/Cyan) */
QPushButton.btn-primary {
    background-color: #4F46E5;
    color: #FFFFFF;
    border: 1px solid #6366F1;
    font-weight: 700;
}

QPushButton.btn-primary:hover {
    background-color: #4338CA;
    border-color: #818CF8;
}

QPushButton.btn-primary:pressed {
    background-color: #3730A3;
}

/* Success Button (Emerald Green) */
QPushButton.btn-success {
    background-color: #059669;
    color: #FFFFFF;
    border: 1px solid #10B981;
    font-weight: 700;
}

QPushButton.btn-success:hover {
    background-color: #047857;
    border-color: #34D399;
}

QPushButton.btn-success:pressed {
    background-color: #065F46;
}

/* Danger / Reset Button (Crimson) */
QPushButton.btn-danger {
    background-color: #DC2626;
    color: #FFFFFF;
    border: 1px solid #EF4444;
    font-weight: 700;
}

QPushButton.btn-danger:hover {
    background-color: #B91C1C;
    border-color: #F87171;
}

/* Small Tool Buttons */
QPushButton.btn-sm {
    padding: 4px 10px;
    font-size: 11px;
    border-radius: 4px;
}

/* =========================================================
   INPUTS, COMBOBOXES, SPINBOXES
   ========================================================= */
QLineEdit, QComboBox, QSpinBox {
    background-color: #0B1120;
    color: #F8FAFC;
    border: 1px solid #28354D;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 12px;
    selection-background-color: #4F46E5;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
    border: 1px solid #38BDF8;
    background-color: #0E1729;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 24px;
    border-left: 1px solid #28354D;
}

QComboBox QAbstractItemView {
    background-color: #0F172A;
    color: #F8FAFC;
    border: 1px solid #334155;
    selection-background-color: #4F46E5;
    selection-color: #FFFFFF;
    padding: 4px;
}

/* =========================================================
   SCROLLBARS
   ========================================================= */
QScrollBar:vertical {
    background-color: #0B0F19;
    width: 10px;
    margin: 0px;
    border-radius: 5px;
}

QScrollBar::handle:vertical {
    background-color: #28354D;
    min-height: 24px;
    border-radius: 5px;
}

QScrollBar::handle:vertical:hover {
    background-color: #38BDF8;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    background-color: #0B0F19;
    height: 10px;
    margin: 0px;
    border-radius: 5px;
}

QScrollBar::handle:horizontal {
    background-color: #28354D;
    min-width: 24px;
    border-radius: 5px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #38BDF8;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* =========================================================
   LABELS & HEADERS
   ========================================================= */
QLabel.heading-1 {
    font-size: 18px;
    font-weight: 800;
    color: #F8FAFC;
    letter-spacing: -0.3px;
}

QLabel.heading-2 {
    font-size: 14px;
    font-weight: 700;
    color: #E2E8F0;
}

QLabel.subtitle {
    font-size: 12px;
    color: #94A3B8;
}

QLabel.badge {
    background-color: #1E293B;
    color: #38BDF8;
    border: 1px solid #28354D;
    border-radius: 4px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 700;
}

QLabel.badge-success {
    background-color: #064E3B;
    color: #34D399;
    border: 1px solid #059669;
    border-radius: 4px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 700;
}

/* =========================================================
   TOOLTIPS
   ========================================================= */
QToolTip {
    background-color: #1E293B;
    color: #F8FAFC;
    border: 1px solid #475569;
    padding: 6px 10px;
    border-radius: 4px;
    font-size: 12px;
}
"""
