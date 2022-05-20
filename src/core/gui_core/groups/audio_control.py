import time

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import rospy

from core.msg import ListLandmarks
from widget_base import WidgetBase


class AudioControl(QGroupBox, WidgetBase):

    def __init__(self, parent):
        super().__init__("Audio Control")
        WidgetBase.__init__(parent)
        
        self.build_widget()

        # ROS publishers
        self.list_landmarks_publisher = rospy.Publisher("/core/list_landmarks", ListLandmarks, queue_size=1)


    def build_widget(self):

        # list landmarks button
        self.list_landmarks_button = QPushButton("List Landmarks")
        self.list_landmarks_button.clicked.connect(self.list_landmarks)
        
        # widget layout
        audio_control_layout = QHBoxLayout()
        audio_control_layout.addWidget(self.list_landmarks_button)
        self.setLayout(audio_control_layout)


    def list_landmarks(self):
        """
        Send ListLandmarks message to trigger audio event
        """
        self.list_landmarks_publisher.publish(ListLandmarks())