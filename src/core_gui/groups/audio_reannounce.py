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

class AudioReannounce(WidgetBase, QGroupBox):

    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Audio Announcement")
        #QFrame.__init__(self)
        
        
        self.build_widget()

        # ROS Publishers
        self.pub_reannounce_obstacles = rospy.Publisher("/core_gui/reannounce_obstacles", Empty, queue_size=1)
        self.pub_reannounce_path_guidance = rospy.Publisher("/core_gui/reannounce_path_guidance", Empty, queue_size=1)


    def build_widget(self):

        self.widget_initialized = False

        # Re-Announce Obstacles Button
        reannounce_obstacles_button = QPushButton("Re-Announce Obstacles")
        reannounce_obstacles_button.clicked.connect(self.publish_reannounce_obstacles)
        #reannounce_obstacles_button.setStyleSheet("background-color : #85c88a")
        
        # Re-Announce Path Guidance
        reannounce_path_guidance_button = QPushButton("Re-Announce Path Guidance")
        reannounce_path_guidance_button.clicked.connect(self.publish_reannounce_path_guidance)
        #reannounce_obstacles_button.setStyleSheet("background-color : #85c88a")

        # widget layout
        layout = QVBoxLayout()
        layout.addWidget(reannounce_obstacles_button)
        layout.addWidget(reannounce_path_guidance_button)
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
    def publish_reannounce_path_guidance(self):
        """
        Send announce obstacles message to trigger audio event
        """
        self.pub_reannounce_path_guidance.publish(Empty())