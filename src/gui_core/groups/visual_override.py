import numpy as np

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import rospy
from sensor_msgs.msg import Image

from core.srv import GUISettingsRequest
from widget_base import WidgetBase
from groups.image_grid import ImageGrid


################################################################################
# Group for stimulation control
################################################################################
class VisualOverride(WidgetBase, QGroupBox):

    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Visual Override")

        self.build_widget()

        # initialize manual output grid
        self.manual_output_grid = self.img_grid.getGrid()

        # ROS Publishers
        self.visual_publisher = rospy.Publisher("/feedback/visual", Image, queue_size=1)


    def build_widget(self):

        # child widgets
        self.img_grid = ImageGrid(self, self.image_grid_changed_callback)
        # WidgetBase
        self.widget_children.append(self.img_grid)

        # Visual Override Toggle
        visual_override_label = QLabel("Override Enable: ")
        self.visual_override_enable_radio = QRadioButton("Enable")  
        self.visual_override_enable_radio.clicked.connect(self.visual_override_enable_radio_callback)  
        self.visual_override_disable_radio = QRadioButton("Disable") 
        self.visual_override_disable_radio.clicked.connect(self.visual_override_disable_radio_callback)  
        self.visual_override_disable_radio.setChecked(True)
        visual_override_layout = QHBoxLayout()
        #visual_override_layout.addWidget(visual_override_label)
        visual_override_layout.addWidget(self.visual_override_enable_radio)
        visual_override_layout.addWidget(self.visual_override_disable_radio)
        visual_override_group = QGroupBox()
        visual_override_group.setLayout(visual_override_layout)
        # visual_override_group.setMaximumHeight(45)

        # Visual Update Mode Toggle
        visual_override_mode_label = QLabel("Override Mode: ")
        self.visual_override_manual_radio = QRadioButton("Manual")
        self.visual_override_continuous_radio = QRadioButton("Continuous")
        self.visual_override_continuous_radio.setChecked(True)
        visual_override_mode_layout = QHBoxLayout()        
        #visual_override_mode_layout.addWidget(visual_override_mode_label)
        visual_override_mode_layout.addWidget(self.visual_override_manual_radio)
        visual_override_mode_layout.addWidget(self.visual_override_continuous_radio)
        visual_override_mode_group = QGroupBox()
        visual_override_mode_group.setLayout(visual_override_mode_layout)
        # visual_override_mode_group.setMaximumHeight(45)
        
        # Manual Update Button
        manual_update_button = QPushButton("Manually Update")
        manual_update_button.clicked.connect(self.manual_update_clicked)

        # # Frequency Field
        # freqLabel = QLabel("Frequency:")
        # self.freqLineEdit = QLineEdit("20")

        # Layout
        layout = QGridLayout()
        layout.addWidget(visual_override_label, 0,0,1,1)
        layout.addWidget(visual_override_group, 0,1,1,1)
        layout.addWidget(visual_override_mode_label, 1,0,1,1)
        layout.addWidget(visual_override_mode_group, 1,1,1,1) 
        layout.addWidget(manual_update_button, 2,0,1,2)
        layout.addWidget(self.img_grid, 3,0,1,2)        
        self.setLayout(layout)        
        # layout = QVBoxLayout()
        # layout.addWidget(visual_override_group)
        # layout.addWidget(visual_override_mode_group)
        # layout.addWidget(manual_update_button)
        # layout.addWidget(self.img_grid)        
        # self.setLayout(layout)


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
    
        # convert grid intensity range from [0,31] to [0,255]
        grid = np.copy(grid * int(8))  
        
        # publish visual override message to ROS
        visual_msg = self.cv_bridge.cv2_to_imgmsg(grid.astype(np.uint8), encoding='mono8')
        self.visual_publisher.publish(visual_msg)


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

    @pyqtSlot()
    def visual_override_disable_radio_callback(self):
        if self.visual_override_disable_radio.isChecked():
            self.state_changed()

    @pyqtSlot()
    def image_grid_changed_callback(self):
        
        # if overriding visual feedback, get grid and publish
        if self.getOverride() and self.getMode == "Continuous":
            self.publish_visual_override_frame(self.img_grid.getGrid())

    @pyqtSlot()
    def manual_update_clicked(self):

        self.manual_output_grid = self.img_grid.getGrid()
        if self.getOverride():
            if self.getMode == "Manual":
                self.publish_visual_override_frame(self.manual_output_grid)
