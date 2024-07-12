from enum import Enum

# pyqt modules
from curses.ascii import LF
from pickle import NONE
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import rospy

# custom modules
from core.srv import *
from std_msgs.msg import Bool
from widget_base import WidgetBase  
from groups.system_monitor import SystemMonitor
from groups.haptic_monitor import HapticMonitor
from groups.vision_feedback_visualization import VisionFeedbackVisualization



class SensorDisplay(WidgetBase, QWidget):

    def __init__(self, parent):
        
        WidgetBase.__init__(self, parent)
        QWidget.__init__(self)

        # child widgets
        self.system_monitor = SystemMonitor(self)
        self.vision_feedback_visualization = VisionFeedbackVisualization(self)
        self.haptic_monitor = HapticMonitor(self)

        # WidgetBase
        self.widget_children.append(self.system_monitor)
        self.widget_children.append(self.vision_feedback_visualization)
        self.widget_children.append(self.haptic_monitor)

        self.build_widget()

        # ROS publishers
        self.pub_show_rgb = rospy.Publisher('/core_gui/show_rgb', Bool, queue_size=1)
        self.pub_show_semantic = rospy.Publisher('/core_gui/show_semantic', Bool, queue_size=1)
        self.pub_show_depth = rospy.Publisher('/core_gui/show_depth', Bool, queue_size=1)
        self.pub_show_obstacle_map = rospy.Publisher('/core_gui/show_obstacle_map', Bool, queue_size=1)

        # sync GUI state with application
        rospy.sleep(0.5)    # wait for core to come online to receive messages
        #self.min_max_depth_display_override_clicked()
        self.show_obstacle_map_checkbox_changed()
        self.show_rgb_checkbox_changed()
        self.show_semantic_checkbox_changed()
        self.show_depth_checkbox_changed()


    def build_widget(self):

        # initialized variable prevents sending GUI state changes for value initialization
        # while building GUI
        self.widget_initialized = False
        
        # sensor group
        # local obstacle map
        self.obstacle_map_img_label = QLabel("Obstacle Map")
        self.obstacle_map_qimg = None
        #  rgb image
        self.rgb_img_label = QLabel("RGB")
        self.rgb_qimg = None
        #  depth image
        self.depth_img_label = QLabel("Depth")
        self.depth_qimg = None
        #  semantic image
        self.semantic_img_label = QLabel("Semantic")        
        self.semantic_qimg = None
        #  layout
        sensor_layout = QGridLayout()
        sensor_layout.addWidget(self.obstacle_map_img_label,    0,0,1,2, Qt.AlignCenter)
        sensor_layout.addWidget(self.rgb_img_label,             1,0,1,2, Qt.AlignCenter)
        sensor_layout.addWidget(self.semantic_img_label,        2,0,1,1, Qt.AlignCenter)
        sensor_layout.addWidget(self.depth_img_label,           2,1,1,1, Qt.AlignCenter)

        self.sensor_inputs = QGroupBox("Image Inputs")
        self.sensor_inputs.setLayout(sensor_layout)

        # controls group
        # show obstacle map
        self.show_obstacle_map_checkbox = QCheckBox("Show Obstacle Map")
        self.show_obstacle_map_checkbox.clicked.connect(self.show_obstacle_map_checkbox_changed)
        self.show_obstacle_map_checkbox.setChecked(True)
        # show rgb
        self.show_rgb_checkbox = QCheckBox("Show RGB")
        self.show_rgb_checkbox.clicked.connect(self.show_rgb_checkbox_changed)
        self.show_rgb_checkbox.setChecked(True)
        # show semantic
        self.show_semantic_checkbox = QCheckBox("Show Semantic")
        self.show_semantic_checkbox.clicked.connect(self.show_semantic_checkbox_changed)
        self.show_semantic_checkbox.setChecked(False)
        # show depth
        self.show_depth_checkbox = QCheckBox("Show Depth")
        self.show_depth_checkbox.clicked.connect(self.show_depth_checkbox_changed)
        self.show_depth_checkbox.setChecked(False)
        # show debug
        self.show_debug_images_checkbox = QCheckBox("Show Debug")
        self.show_debug_images_checkbox.clicked.connect(self.gui_state_changed)
        self.show_debug_images_checkbox.setChecked(False)

        #
        # Depth controls removed because depth image is now converted 
        # to grayscale image and downsampled prior to being sent to GUI
        #
        # # depth intensity scale override
        # #max_display_depth_label = QLabel("Min/Max Depth Override")
        # self.min_max_depth_display_override = QCheckBox("Min/Max Depth Override")
        # self.min_max_depth_display_override.clicked.connect(self.min_max_depth_display_override_clicked)
        # self.min_max_depth_display_override.setChecked(False)
        # # min depth display
        # self.min_display_depth_dspinbox = QDoubleSpinBox()
        # self.min_display_depth_dspinbox.setKeyboardTracking(False) # don't emit change signals while typing (i.e., wait for "enter" or focus change)
        # self.min_display_depth_dspinbox.valueChanged.connect(self.min_display_depth_changed)
        # self.min_display_depth_dspinbox.setRange(1., 20.)
        # self.min_display_depth_dspinbox.setSingleStep(0.1)
        # self.min_display_depth_dspinbox.setValue(1.)
        # self.min_display_depth_dspinbox.setEnabled(False)
        # # max depth display
        # self.max_display_depth_dspinbox = QDoubleSpinBox()
        # self.max_display_depth_dspinbox.setKeyboardTracking(False) # don't emit change signals while typing (i.e., wait for "enter" or focus change)
        # self.max_display_depth_dspinbox.valueChanged.connect(self.max_display_depth_changed)
        # self.max_display_depth_dspinbox.setRange(1., 20.)
        # self.max_display_depth_dspinbox.setSingleStep(0.1)
        # self.max_display_depth_dspinbox.setValue(5.)
        # self.max_display_depth_dspinbox.setEnabled(False)

        # layout
        controls_layout = QGridLayout()
        controls_layout.addWidget(self.show_obstacle_map_checkbox,  0,0,1,3)
        controls_layout.addWidget(self.show_rgb_checkbox,           1,0,1,3)
        controls_layout.addWidget(self.show_semantic_checkbox,      2,0,1,3)
        controls_layout.addWidget(self.show_depth_checkbox,         3,0,1,3)
        controls_layout.addWidget(self.show_debug_images_checkbox,  4,0,1,3)
        # controls_layout.addWidget(self.min_max_depth_display_override, 0,0,1,1)
        # controls_layout.addWidget(self.min_display_depth_dspinbox,     0,1,1,1)
        # controls_layout.addWidget(self.max_display_depth_dspinbox,     0,2,1,1)
        
        controls_group = QGroupBox("Image Enable/Disable")
        controls_group.setLayout(controls_layout)

        # widget layout
        layout = QGridLayout()
        layout.setAlignment(Qt.AlignTop)
        layout.addWidget(self.system_monitor,                   0,0,1,2)
        layout.addWidget(self.vision_feedback_visualization,    1,0,1,1, Qt.AlignCenter)
        layout.addWidget(self.haptic_monitor,                   1,1,1,1, Qt.AlignCenter)
        layout.addWidget(self.sensor_inputs,                    2,0,1,2, Qt.AlignCenter)
        layout.addWidget(controls_group,                        3,0,1,2)
        #layout.setRowStretch(4, 1) # expand empty last row to fill available vertical space
        self.setLayout(layout)

        # self.vision_min_depth = self.min_display_depth_dspinbox.value()
        # self.vision_max_depth = self.max_display_depth_dspinbox.value()
        self.widget_initialized = True


    def show_rgb_checkbox_changed(self):
        if not self.show_rgb_checkbox.isChecked():
            # clear current image
            self.rgb_img_label.setText("RGB")
        self.pub_show_rgb.publish(Bool(self.show_rgb_checkbox.isChecked()))

    def show_semantic_checkbox_changed(self):
        if not self.show_semantic_checkbox.isChecked():
            # clear current image
            self.semantic_img_label.setText("Semantic")
        self.pub_show_semantic.publish(Bool(self.show_semantic_checkbox.isChecked()))

    def show_depth_checkbox_changed(self):
        if not self.show_depth_checkbox.isChecked():
            # clear current image
            self.depth_img_label.setText("Depth")
        self.pub_show_depth.publish(Bool(self.show_depth_checkbox.isChecked()))

    def show_obstacle_map_checkbox_changed(self):
        if not self.show_obstacle_map_checkbox.isChecked():
            # clear current image
            self.obstacle_map_img_label.setText("Obstacle Map")
        self.pub_show_obstacle_map.publish(Bool(self.show_obstacle_map_checkbox.isChecked()))


    # def min_max_depth_display_override_clicked(self):
    #     if self.min_max_depth_display_override.isChecked():
    #         self.max_display_depth_dspinbox.setEnabled(True)
    #         self.min_display_depth_dspinbox.setEnabled(True)
    #     else:
    #         self.max_display_depth_dspinbox.setEnabled(False)
    #         self.min_display_depth_dspinbox.setEnabled(False)
    #         self.min_display_depth_dspinbox.setValue(self.vision_min_depth)
    #         self.max_display_depth_dspinbox.setValue(self.vision_max_depth)

    # def min_display_depth_changed(self):
    #     self.set_min_display_depth(self.min_display_depth_dspinbox.value())

    # def max_display_depth_changed(self):
    #     self.set_max_display_depth(self.max_display_depth_dspinbox.value())


    def set_function_to_tactor_indexes(self, function_to_tactor_index):
        self.haptic_monitor.set_function_to_tactor_indexes(function_to_tactor_index)

    def set_vision_feedback_image(self, qImg: QImage):
        self.vision_feedback_visualization.setImg(qImg)

    def set_local_obstacle_map_image(self, qImg: QImage):
        # a local copy of QImage is needed since QImage shares memory with the
        # img.data used to create the QImage and may drop out of scope any time
        self.obstacle_map_qimg = qImg.copy()
        self.obstacle_map_img_label.setPixmap(QPixmap.fromImage(self.obstacle_map_qimg))

    def set_rgb_image(self, qImg: QImage):
        # a local copy of QImage is needed since QImage shares memory with the
        # img.data used to create the QImage and may drop out of scope any time
        self.rgb_qimg = qImg.copy()
        self.rgb_img_label.setPixmap(QPixmap.fromImage(self.rgb_qimg))

    def set_depth_image(self, qImg: QImage):
        # a local copy of QImage is needed since QImage shares memory with the
        # img.data used to create the QImage and may drop out of scope any time
        self.depth_qimg = qImg.copy()
        self.depth_img_label.setPixmap(QPixmap.fromImage(self.depth_qimg))

    def set_semantic_image(self, qImg: QImage):
        # a local copy of QImage is needed since QImage shares memory with the
        # img.data used to create the QImage and may drop out of scope any time
        self.semantic_qimg = qImg.copy()
        self.semantic_img_label.setPixmap(QPixmap.fromImage(self.semantic_qimg))

    def set_haptic_state(self, actuator_states):
        self.haptic_monitor.set_tactor_index_states(actuator_states)

    def set_haptic_fault(self):
        self.haptic_monitor.set_haptic_fault()

    def rotateImage(self, qImg, rot_deg):
        """
        Return pixmap for rotated input image
        """
        pixmap = QPixmap.fromImage(self.qImg)
        tr = QTransform()
        tr.rotate(rot_deg)
        return pixmap.transformed(tr)


    def disable_debug_images(self):
        self.show_debug_images_checkbox.setChecked(False)
        self.gui_state_changed()

    def is_debug_images_enabled(self):
        return self.show_debug_images_checkbox.isChecked()


    #---------------------
    # Qt Slots
    #---------------------

    @pyqtSlot()
    def gui_state_changed(self):
        if self.widget_initialized:
            self.state_changed()


    #---------------------
    # Widget Base Methods
    #---------------------

    def get_state(self, settings):

        settings = WidgetBase.get_state(self, settings)

        # debug images enabled
        settings.debug_images_enable = self.show_debug_images_checkbox.isChecked()

        return settings


    def set_state(self, settings: GUISettingsResponse):
        """
        Set widget values to the argument settings; for this function return a boolean
        for whether the state changed or not (rather than calling the state changed function
        used for changes from GUI callbacks) so that the state changed function isn't called
        several times by different widgets for the same set of changes in case the settings
        argument includes changes for multiple different widgets all at once.

        Returns
            True:   a setting was changed
            False:  no setting changed (current settings already match the requested settings)
        """

        # propagate to widget children
        state_change = WidgetBase.set_state(self, settings)

        # debug images enable
        if self.show_debug_images_checkbox.isChecked() != settings.debug_images_enable:
            self.show_debug_images_checkbox.setChecked(settings.debug_images_enable)
            state_change = True

        # # min / max display depth
        # if self.vision_min_depth != settings.vision_min_depth:
        #     self.vision_min_depth = settings.vision_min_depth
        #     if not self.min_max_depth_display_override.isChecked():
        #         self.min_display_depth_dspinbox.setValue(settings.vision_min_depth)
        #     state_change = True
        # if self.vision_max_depth != settings.vision_max_depth:
        #     self.vision_max_depth = settings.vision_max_depth
        #     if not self.min_max_depth_display_override.isChecked():
        #         self.max_display_depth_dspinbox.setValue(settings.vision_max_depth)
        #     state_change = True

        return state_change


# For Debug
# if __name__ == '__main__':
#     App = QApplication(sys.argv) 
#     core_window = SensorDisplay(None)
#     core_window.update()
#     core_window.show()
#     App.exec()
