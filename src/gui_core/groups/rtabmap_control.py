import time

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import rospy

from widget_base import WidgetBase
import rosservice
from std_srvs.srv import *


class MapControl(WidgetBase, QGroupBox):

    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Map Control")
        self.clear_map_query = rospy.ServiceProxy('/rtabmap/clear_registered_map', Empty)
        self.build_widget()

        # ROS services
        


    def build_widget(self):

        # list landmarks button
        self.clear_map_button = QPushButton("Clear Registered Map")
        self.clear_map_button.clicked.connect(self.clear_map)
        
        # widget layout
        map_control_layout = QHBoxLayout()
        map_control_layout.addWidget(self.clear_map_button)
        self.setLayout(map_control_layout)


    #---------------------
    # Qt Slots
    #
    #  NOTE: the decorator @pyqtSlot() is optional, but is required in some cases
    #        and has the advantage of reducing the amount of memory used and is slightly faster
    #
    #---------------------

    @pyqtSlot()
    def clear_map(self):
        """
        Send /rtabmap/clear_registered_map service call
        """
        clear_map_req = EmptyRequest()  
             
        try:
            response = self.clear_map_query(clear_map_req)

        except rospy.ServiceException as e:
            print("Service call failed: %s"%e)
            return
        
        
        
        