import time

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import rospy

from core.msg import ListLandmarks
from widget_base import WidgetBase


class AudioControl(WidgetBase, QGroupBox):

    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Audio Control")
        
        self.build_widget()

        # ROS publishers
        self.list_landmarks_publisher = rospy.Publisher("/core/announce_landmarks", ListLandmarks, queue_size=1)


    def build_widget(self):

        # list landmarks button
        self.list_landmarks_button = QPushButton("List Landmarks")
        self.list_landmarks_button.clicked.connect(self.announce_landmarks)
        
        # widget layout
        audio_control_layout = QHBoxLayout()
        audio_control_layout.addWidget(self.list_landmarks_button)
        self.setLayout(audio_control_layout)


    #---------------------
    # Qt Slots
    #
    #  NOTE: the decorator @pyqtSlot() is optional, but is required in some cases
    #        and has the advantage of reducing the amount of memory used and is slightly faster
    #
    #---------------------

    @pyqtSlot()
    def announce_landmarks(self):
        """
        Send ListLandmarks message to trigger audio event
        """
        self.list_landmarks_publisher.publish(ListLandmarks())