from enum import Enum

# pyqt modules
from curses.ascii import LF
from pickle import NONE
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import rospy

# custom modules
from core.srv import GUISettingsRequest
from widget_base import WidgetBase
from groups.haptic_monitor import HapticMonitor
from groups.vision_feedback_visualization import VisionFeedbackVisualization


class DebugWindow(WidgetBase, QWidget):

    def __init__(self, widget_parent, close_event_callback=None):
        
        WidgetBase.__init__(self, widget_parent)
        QWidget.__init__(self)

        self.close_event_callback = close_event_callback
        self.build_widget()


    def build_widget(self):

        # debug image 1
        self.debug_qimg1 = None
        self.debug_img1_label = QLabel("Debug Image 1")

        # layout
        main_layout = QGridLayout()
        main_layout.addWidget(self.debug_img1_label, 0,0,1,1)
        self.setLayout(main_layout)


    # this event is called when the close button is clicked on the debug window
    def closeEvent(self, event):

        # notify outer scope of close event
        if self.close_event_callback is not None:
            self.close_event_callback()

        # stop propagation of this event
        event.accept()


    def set_debug_image1(self, qImg: QImage, qt_format=QImage.Format_RGB888):
        self.debug_qimg1 = qImg.copy()
        self.debug_img1_label.setPixmap(QPixmap.fromImage(self.debug_qimg1))
