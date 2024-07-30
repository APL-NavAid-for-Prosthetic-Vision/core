import numpy as np

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import rospy
from cv_bridge import CvBridge
from sensor_msgs.msg import Image
from std_srvs.srv import SetBool, SetBoolRequest, SetBoolResponse

from core.srv import GUISettingsRequest, GUISettingsResponse
from widget_base import WidgetBase
from groups.image_grid import ImageGrid


################################################################################
# Group for stimulation control
################################################################################
class VisionOverride(WidgetBase, QGroupBox):

    def __init__(self, parent, vision_override_rostopic='/feedback/vision'):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Vision Override")

        self.build_widget()

        # initialize manual output grid
        self.manual_output_grid = self.img_grid.getGrid()

        # ROS Services
        self.vision_override_enable_query = rospy.ServiceProxy('/core/set_vision_override', SetBool)

        # ROS Publishers
        if vision_override_rostopic:
            self.vision_publisher = rospy.Publisher(vision_override_rostopic, Image, queue_size=2)
            self.cv_bridge = CvBridge()
        else:
            self.vision_publisher = None


    def build_widget(self):

        self.widget_initialized = False

        # child widgets
        self.img_grid = ImageGrid(self, self.image_grid_changed_callback, 450)
        # WidgetBase
        self.widget_children.append(self.img_grid)

        # Override Enable Radio
        vision_override_label = QLabel("Override Enable: ")
        self.vision_override_enable_radio = QRadioButton("Enable")  
        self.vision_override_enable_radio.clicked.connect(self.vision_override_enable_radio_callback)  
        self.vision_override_disable_radio = QRadioButton("Disable") 
        # it is not a typo that both enable and disable radios use the same enable radio callback
        self.vision_override_disable_radio.clicked.connect(self.vision_override_enable_radio_callback)
        self.vision_override_disable_radio.setChecked(True)
        self.vision_override_button_group = QButtonGroup()
        self.vision_override_button_group.addButton(self.vision_override_enable_radio)
        self.vision_override_button_group.addButton(self.vision_override_disable_radio)

        # Override Mode Radio
        vision_override_mode_label = QLabel("Override Mode: ")
        self.vision_override_manual_radio = QRadioButton("Manual")
        self.vision_override_manual_radio.clicked.connect(self.vision_override_mode_radio_callback)
        self.vision_override_continuous_radio = QRadioButton("Continuous")
        self.vision_override_continuous_radio.setChecked(True)
        self.vision_override_continuous_radio.clicked.connect(self.vision_override_mode_radio_callback)
        self.vision_override_mode_button_group = QButtonGroup()
        self.vision_override_mode_button_group.addButton(self.vision_override_manual_radio)
        self.vision_override_mode_button_group.addButton(self.vision_override_continuous_radio)

        # Manual Update Button
        manual_update_button = QPushButton("Manually Update")
        manual_update_button.clicked.connect(self.manual_update_clicked)

        # Layout
        layout = QGridLayout()
        layout.addWidget(vision_override_label, 0,0,1,1)
        layout.addWidget(self.vision_override_enable_radio, 0,1,1,1)
        layout.addWidget(self.vision_override_disable_radio, 0,2,1,1)
        layout.addWidget(vision_override_mode_label, 1,0,1,1)
        layout.addWidget(self.vision_override_manual_radio, 1,1,1,1)
        layout.addWidget(self.vision_override_continuous_radio, 1,2,1,1)
        layout.addWidget(manual_update_button, 2,0,1,3)
        layout.addWidget(self.img_grid, 3,0,1,3)        
        self.setLayout(layout)

        self.widget_initialized = True


    # ROS Publishing

    def publish_vision_override_enable(self):

        msg = SetBoolRequest()
        msg.data = self.vision_override_enable_radio.isChecked()

        try:
            # send vision override enable request
            resp = self.vision_override_enable_query(msg)
            self.vision_override_enable_radio.setChecked(resp.success)
        except rospy.ServiceException as e:
            rospy.logwarn(f"CoreGUI: set vision override service request failed: {e}")


    def publish_vision_override_frame(self, grid):

        if self.vision_publisher:
            # convert grid intensity range from [0,31] to [0,255]
            grid = np.copy(grid * int(8))  
            
            # publish vision override frame
            vision_msg = self.cv_bridge.cv2_to_imgmsg(grid.astype(np.uint8), encoding='mono8')
            self.vision_publisher.publish(vision_msg)
        else:
            rospy.logerr("no rostopic specified for GUI vision override")


    # Base Widget Methods

    def get_state(self, settings: GUISettingsRequest):
        """
        Update the settings argument with the state info of this widget
        """

        # propagate to widget children
        settings = WidgetBase.get_state(self, settings)

        #
        # Due to sensitivity to race condition, vision override is handled by a direct
        # service call to core rather than the ROS state message
        #

        # # vision override
        # if self.vision_override_enable_radio.isChecked():
        #     settings.vision_override = True
        # else:
        #     settings.vision_override = False

        return settings


    def set_state(self, settings: GUISettingsResponse):
        """
        Set widget values to the argument settings
        Returns
            True:   settings changed
            False:  no settings changed
        """

        # propagate to widget children
        state_change = WidgetBase.set_state(self, settings)
        
        #
        # Due to sensitivity to race condition, vision override is handled by a direct
        # service call to core rather than the ROS state message
        #

        # # override vision feedback
        # if settings.vision_override and not self.vision_override_enable_radio.isChecked():
        #     self.vision_override_enable_radio.setChecked(True)
        #     self.vision_override_disable_radio.setChecked(False)
        #     state_change = True
        # elif not settings.vision_override and not self.vision_override_disable_radio.isChecked():
        #     self.vision_override_enable_radio.setChecked(False)
        #     self.vision_override_disable_radio.setChecked(True)
        #     state_change = True

        return state_change


    ### Getter functions
    # Control Mode
    def getMode(self): 
        if self.vision_override_continuous_radio.isChecked():
            return "Continuous"
        elif self.vision_override_manual_radio.isChecked():
            return "Manual"
        else:
            rospy.logerr("CoreGUI: unrecognized vision override mode")
            return None

    # Simulation Enabled
    def visionOverrideEnabled(self): 
        if self.vision_override_enable_radio.isChecked(): return True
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


    def update_vision_override_output(self):
        if self.visionOverrideEnabled():
            self.publish_vision_override_frame(self.getGrid())


    #---------------------
    # Qt Slots
    #
    #  NOTE: the decorator @pyqtSlot() is optional, but is required in some cases
    #        and has the advantage of reducing the amount of memory used and is slightly faster
    #
    #---------------------

    @pyqtSlot()
    def vision_override_enable_radio_callback(self):

        # first set vision override flag in core so that core doesn't
        # keep publishing to vision feedback after the vision override frame
        # is published
        self.publish_vision_override_enable()

        # then update vision override output
        self.update_vision_override_output()

    # @pyqtSlot()
    # def vision_override_enable_radio_callback(self):
    #     if self.vision_override_enable_radio.isChecked():
    #         self.update_vision_override_output()

    #         if self.widget_initialized:
    #             self.state_changed()

    # @pyqtSlot()
    # def vision_override_disable_radio_callback(self):
    #     if self.vision_override_disable_radio.isChecked():

    #         if self.widget_initialized:
    #             self.state_changed()


    @pyqtSlot()
    def vision_override_mode_radio_callback(self):

        if self.vision_override_manual_radio.isChecked():
            # update manual output grid to match current grid when manual mode is first enabled
            self.manual_output_grid = self.img_grid.getGrid()
        
        elif self.vision_override_continuous_radio.isChecked():
            # update vision override output in case current grid values do not match the current output
            self.update_vision_override_output()

    @pyqtSlot()
    def image_grid_changed_callback(self):
        self.update_vision_override_output()

    @pyqtSlot()
    def manual_update_clicked(self):
        self.manual_output_grid = self.img_grid.getGrid()
        self.update_vision_override_output()
