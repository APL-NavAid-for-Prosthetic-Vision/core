import time

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import rospy

from widget_base import WidgetBase
import rosservice
from std_srvs.srv import *
from core.srv import GUISettingsRequest
from core.srv import GUISettingsResponse

class MapControl(WidgetBase, QGroupBox):

    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Map Control")
        self.widget_initialized = False
        self.clear_map_query = rospy.ServiceProxy('/rtabmap/clear_registered_map', Empty)
        
        
        self.build_widget()

        # ROS services
        


    def build_widget(self):


        self.localization_mode_dynamic_update_check_box = QCheckBox("Localization Mode Dynamic Update")
        self.localization_mode_dynamic_update_check_box.clicked.connect(self.gui_state_changed)
        # list landmarks button
        self.clear_map_button = QPushButton("Clear Registered Map")
        self.clear_map_button.clicked.connect(self.clear_map)
        
        # widget layout
        map_control_layout = QVBoxLayout()
        map_control_layout.addWidget(self.localization_mode_dynamic_update_check_box)
        map_control_layout.addWidget(self.clear_map_button)
        self.setLayout(map_control_layout)

        self.widget_initialized = True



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
        
    def get_state(self, settings: GUISettingsRequest):
        settings.map_always_update = self.localization_mode_dynamic_update_check_box.isChecked()
        return settings
    
    def set_state(self, settings: GUISettingsResponse):
        state_change = False
        if settings.map_always_update == True and self.localization_mode_dynamic_update_check_box.isChecked() != True:
            self.localization_mode_dynamic_update_check_box.setChecked(True)
            state_change = True
        elif settings.map_always_update == False and self.localization_mode_dynamic_update_check_box.isChecked() == True:
            self.localization_mode_dynamic_update_check_box.setChecked(False)
            state_change = True

        return state_change
    #---------------------
    # Qt Slots
    #
    #  NOTE: the decorator @pyqtSlot() is optional, but is required in some cases
    #        and has the advantage of reducing the amount of memory used and is slightly faster
    #
    #---------------------

    @pyqtSlot()
    def gui_state_changed(self):
        if self.widget_initialized:
            self.state_changed()