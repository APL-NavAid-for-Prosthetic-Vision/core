import numpy as np

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import rospy
from cv_bridge import CvBridge
from sensor_msgs.msg import Image

from core.srv import GUISettingsRequest
from widget_base import WidgetBase
from groups.image_grid import ImageGrid


################################################################################
# Group for stimulation control
################################################################################
class VisualOverride(WidgetBase, QGroupBox):

    def __init__(self, parent, visual_override_rostopic='feedback/visual'):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Visual Override")

        self.build_widget()

        # initialize manual output grid
        self.manual_output_grid = self.img_grid.getGrid()

        # ROS Publishers
        if visual_override_rostopic:
            self.visual_publisher = rospy.Publisher(visual_override_rostopic, Image, queue_size=1)
            self.cv_bridge = CvBridge()
        else:
            self.visual_publisher = None


    def build_widget(self):

        # child widgets
        self.img_grid = ImageGrid(self, self.image_grid_changed_callback, 600)
        # WidgetBase
        self.widget_children.append(self.img_grid)

        # Override Enable Radio
        visual_override_label = QLabel("Override Enable: ")
        self.visual_override_enable_radio = QRadioButton("Enable")  
        self.visual_override_enable_radio.clicked.connect(self.visual_override_enable_radio_callback)  
        self.visual_override_disable_radio = QRadioButton("Disable") 
        self.visual_override_disable_radio.clicked.connect(self.visual_override_disable_radio_callback)  
        self.visual_override_disable_radio.setChecked(True)
        self.visual_override_button_group = QButtonGroup()
        self.visual_override_button_group.addButton(self.visual_override_enable_radio)
        self.visual_override_button_group.addButton(self.visual_override_disable_radio)

        # Override Mode Radio
        visual_override_mode_label = QLabel("Override Mode: ")
        self.visual_override_manual_radio = QRadioButton("Manual")
        self.visual_override_manual_radio.clicked.connect(self.visual_override_manual_radio_callback)
        self.visual_override_continuous_radio = QRadioButton("Continuous")
        self.visual_override_continuous_radio.setChecked(True)
        self.visual_override_mode_button_group = QButtonGroup()
        self.visual_override_mode_button_group.addButton(self.visual_override_manual_radio)
        self.visual_override_mode_button_group.addButton(self.visual_override_continuous_radio)

        # Manual Update Button
        manual_update_button = QPushButton("Manually Update")
        manual_update_button.clicked.connect(self.manual_update_clicked)

        # Layout
        layout = QGridLayout()
        layout.addWidget(visual_override_label, 0,0,1,1)
        layout.addWidget(self.visual_override_enable_radio, 0,1,1,1)
        layout.addWidget(self.visual_override_disable_radio, 0,2,1,1)
        layout.addWidget(visual_override_mode_label, 1,0,1,1)
        layout.addWidget(self.visual_override_manual_radio, 1,1,1,1)
        layout.addWidget(self.visual_override_continuous_radio, 1,2,1,1)
        layout.addWidget(manual_update_button, 2,0,1,3)
        layout.addWidget(self.img_grid, 3,0,1,3)        
        self.setLayout(layout)      


    def get_state(self, settings: GUISettingsRequest):
        """
        Update the settings argument with the state info of this widget
        """

        # propagate to widget children
        settings = WidgetBase.get_state(self, settings)

        # visual override
        if self.visual_override_enable_radio.isChecked():
            settings.visual_override = True
        else:
            settings.visual_override = False

        return settings


    def set_state(self, settings: GUISettingsRequest):
        """
        Set widget values to the argument settings
        Returns
            True:   settings changed
            False:  no settings changed
        """

        # propagate to widget children
        state_change = WidgetBase.set_state(self, settings)
        
        # override visual feedback
        if settings.visual_override and not self.visual_override_enable_radio.isChecked():
            self.visual_override_enable_radio.setChecked(True)
            self.visual_override_disable_radio.setChecked(False)
            state_change = True
        elif not settings.visual_override and not self.visual_override_disable_radio.isChecked():
            self.visual_override_enable_radio.setChecked(False)
            self.visual_override_disable_radio.setChecked(True)
            state_change = True

        return state_change


    def publish_visual_override_frame(self, grid):

        if self.visual_publisher:
            # convert grid intensity range from [0,31] to [0,255]
            grid = np.copy(grid * int(8))  
            
            # publish visual override message to ROS
            visual_msg = self.cv_bridge.cv2_to_imgmsg(grid.astype(np.uint8), encoding='mono8')
            self.visual_publisher.publish(visual_msg)
        else:
            rospy.logerr("no rostopic specified for GUI visual override")


    ### Getter functions
    # Control Mode
    def getMode(self): 
        if self.visual_override_continuous_radio.isChecked(): return "Continuous"
        else: return "Manual"

    # Simulation Enabled
    def getOverride(self): 
        if self.visual_override_enable_radio.isChecked(): return True
        else: return False

    # get grid width
    def getWidth(self): return np.shape(self.img_grid.getGrid())[1]

    # get grid height
    def getHeight(self): return np.shape(self.img_grid.getGrid())[0]

    # get grid rotation
    def getRotation(self): return self.img_grid.rotated_grid.rotation

    # get output grid
    def getGrid(self):

        # output mode is continuous
        if self.getMode() == "Continuous":    
            grid = self.img_grid.getGrid()             
        # output mode is manual
        elif self.getMode() == "Manual":
            grid = self.manual_output_grid
        else: assert(False)

        return grid

    # # Frequency
    # def getFrequency(self):
    #     while True:
    #         try:
    #             value = float(self.freqLineEdit.text())
    #             if value != 0.0:
    #                 return value
    #         except ValueError:
    #             pass        

    # ### Setter functions
    # # Set Frequency
    # def setFrequency(self, freq):
    #     return self.freqLineEdit.setText(str(freq))


    #---------------------
    # Qt Slots
    #
    #  NOTE: the decorator @pyqtSlot() is optional, but is required in some cases
    #        and has the advantage of reducing the amount of memory used and is slightly faster
    #
    #---------------------

    @pyqtSlot()
    def visual_override_enable_radio_callback(self):
        if self.visual_override_enable_radio.isChecked():
            self.state_changed()
            self.update_visual_override_output()

    @pyqtSlot()
    def visual_override_disable_radio_callback(self):
        if self.visual_override_disable_radio.isChecked():
            self.state_changed()

    @pyqtSlot()
    def visual_override_manual_radio_callback(self):
        if self.visual_override_manual_radio.isChecked():
            # update manual output grid to match current grid when manual mode first enabled
            self.manual_output_grid = self.img_grid.getGrid()

    @pyqtSlot()
    def image_grid_changed_callback(self):
        self.update_visual_override_output()

    @pyqtSlot()
    def manual_update_clicked(self):
        self.manual_output_grid = self.img_grid.getGrid()
        self.update_visual_override_output()


    def update_visual_override_output(self):
        if self.getOverride():
            self.publish_visual_override_frame(self.getGrid())