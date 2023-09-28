import time

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import rospy
from std_msgs.msg import Empty

from widget_base import WidgetBase
from core.srv import GUISettingsRequest
from core.srv import GUISettingsResponse

class OtherControl(WidgetBase, QFrame):

    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QFrame.__init__(self)
        #self.setContentsMargins(0,0,0,0)
        
        self.build_widget()

        # ROS Publishers
        self.pub_reannounce_obstacles = rospy.Publisher("/core_gui/reannounce_obstacles", Empty, queue_size=1)
        self.pub_announce_landmarks = rospy.Publisher("/core_gui/announce_landmarks", Empty, queue_size=1)


    def build_widget(self):

        self.widget_initialized = False

        # Re-Announce Obstacles Button
        reannounce_obstacles_button = QPushButton("Re-Announce Obstacles in View")
        reannounce_obstacles_button.clicked.connect(self.publish_reannounce_obstacles)
        reannounce_obstacles_button.setStyleSheet("background-color : #85c88a")
        
        # Announce Landmarks Button
        announce_landmarks_button = QPushButton("Announce Landmarks")
        announce_landmarks_button.clicked.connect(self.publish_announce_landmarks)
        announce_landmarks_button.setEnabled(False)

        # widget layout
        layout = QVBoxLayout()
        layout.addWidget(reannounce_obstacles_button)
        layout.addWidget(announce_landmarks_button)
        self.setLayout(layout)

        self.widget_initialized = True


    #---------------------
    # Qt Slots
    #---------------------

    @pyqtSlot()
    def publish_reannounce_obstacles(self):
        """
        Send announce obstacles message to trigger audio event
        """
        self.pub_reannounce_obstacles.publish(Empty())

    @pyqtSlot()
    def publish_announce_landmarks(self):
        """
        Send announce landmarks message to trigger audio event
        """
        self.pub_announce_landmarks.publish(Empty())