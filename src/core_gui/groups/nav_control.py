# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import os
import rospy
import traceback

# ROS
from geometry_msgs.msg import Point

# custom modules
from rtabmap_ros.srv import *
from widget_base import WidgetBase
from core.srv import GUISettingsRequest, GUISettingsResponse


################################################################################
# Group for frame sequence window
################################################################################
class NavControl(WidgetBase, QGroupBox):

    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Nav Control")

        self.build_widget()

        self.current_waypoint_index = None

        # ROS publishers 
        self.pub_goal_coordinate = rospy.Publisher("/core_gui/set_goal_coordinate", Point, queue_size=1)

        # ROS subscribers
        rospy.Subscriber("/core/set_goal_coordinate", Point, self.set_goal_coordinate_callback)


    def build_widget(self):

        # initialized variable prevents sending GUI state changes for value initialization
        # while building GUI
        self.widget_initialized = False

        # start nav button
        self.start_nav_button = QPushButton("Start Nav")
        self.start_nav_button.clicked.connect(self.start_nav_clicked_callback)     
        # stop nav button
        self.stop_nav_button = QPushButton("Stop Nav")
        self.stop_nav_button.clicked.connect(self.stop_nav_clicked_callback)
        # initialize start/stop buttons
        self.set_navigating(False)
        # close map (rtabmap) - button - saves the map to database.
        self.close_map_button = QPushButton("Close Map")
        self.close_map_button.clicked.connect(self.close_map_clicked_callback)
        self.close_map_button.setEnabled(True)

        # Goal Group
        goal_group = QGroupBox()
        self.goal_coord_label = QLabel("Goal Coord ")
        self.goalCoordX_Label = QLabel("X: ")
        self.goalCoordY_Label = QLabel("Y: ")
        self.goalCoordX_LineEdit = QLineEdit("0")
        self.goalCoordX_LineEdit.setEnabled(False)
        self.goalCoordY_LineEdit = QLineEdit("0")
        self.goalCoordY_LineEdit.setEnabled(False)
        self.goalCoordX_LineEdit.setMaxLength(6)
        self.goalCoordY_LineEdit.setMaxLength(6)
        self.set_goal_coord_button = QPushButton("Set Goal Coord")
        self.set_goal_coord_button.clicked.connect(self.set_goal_coord_button_callback)
        self.set_goal_coord_button.setEnabled(False)
        # goal type
        self.goal_type_options = [
            'Waypoint',
            'Landmark',
            'Coordinate',
            'None'
        ]
        goal_type_label = QLabel("Goal Type")
        self.goal_type_combo = QComboBox()
        self.goal_type_combo.insertItems(0, self.goal_type_options)
        self.goal_type_combo.currentIndexChanged.connect(self.goal_type_changed)
        self.goal_type_combo.setCurrentIndex(0)
        # straight path override
        self.straight_path_override_checkbox = QCheckBox("Straight Path to Goal Override")
        self.straight_path_override_checkbox.clicked.connect(self.gui_state_changed)
        self.straight_path_override_checkbox.setChecked(False)
        # size
        goal_reached_distance_label = QLabel("Goal Reached Distance")
        self.goal_reached_distance_dspinbox = QDoubleSpinBox()
        self.goal_reached_distance_dspinbox.setKeyboardTracking(False)
        self.goal_reached_distance_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.goal_reached_distance_dspinbox.setRange(.1, 3)
        self.goal_reached_distance_dspinbox.setSingleStep(0.1)
        self.goal_reached_distance_dspinbox.setValue(1.0)
        # layout
        goal_layout = QGridLayout()
        goal_layout.addWidget(goal_type_label,            0, 0, 1, 1)
        goal_layout.addWidget(self.goal_type_combo,       0, 1, 1, 2)
        goal_layout.addWidget(self.set_goal_coord_button, 0, 4, 1, 2)
        goal_layout.addWidget(self.goal_coord_label,      1, 0, 1, 1)
        goal_layout.addWidget(self.goalCoordX_Label,      1, 1, 1, 1, Qt.AlignRight)
        goal_layout.addWidget(self.goalCoordX_LineEdit,   1, 2, 1, 1)
        goal_layout.addWidget(self.goalCoordY_Label,      1, 3, 1, 1, Qt.AlignRight)
        goal_layout.addWidget(self.goalCoordY_LineEdit,   1, 4, 1, 1)
        goal_layout.addWidget(self.straight_path_override_checkbox, 2, 0, 1, 5)
        goal_layout.addWidget(self.goal_reached_distance_dspinbox,  3, 0, 1, 5)
        goal_group.setLayout(goal_layout)        


        # Goal Settings Group
        goal_settings_group = QGroupBox()
        # visibility
        self.goal_visibility_options = [            
            'None',
            'Waypoint',
            'FinalGoal',
            'Path'
        ]
        visible_label = QLabel("Visibility")
        self.goal_visibility_combo = QComboBox()
        self.goal_visibility_combo.insertItems(0, self.goal_visibility_options)
        self.goal_visibility_combo.currentIndexChanged.connect(self.gui_state_changed)
        self.goal_visibility_combo.setCurrentIndex(1)
        self.goal_visibility_combo.setMaximumWidth(70)
        # occlusion control
        self.show_occluded_goals_checkbox = QCheckBox("Show Occluded")
        self.show_occluded_goals_checkbox.clicked.connect(self.gui_state_changed)
        self.show_occluded_goals_checkbox.setChecked(False)
        # blink
        self.blink_checkbox = QCheckBox("Blink")
        self.blink_checkbox.clicked.connect(self.blink_checkbox_changed)
        self.blink_checkbox.setChecked(True)
        # blink rate
        blink_rate_label = QLabel("Blink (Hz)")
        self.blink_rate_dspinbox = QDoubleSpinBox()
        self.blink_rate_dspinbox.setKeyboardTracking(False)
        self.blink_rate_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.blink_rate_dspinbox.setRange(0.1, 5.)
        self.blink_rate_dspinbox.setSingleStep(0.1)
        self.blink_rate_dspinbox.setValue(1.0)
        # depth limiting control
        self.limit_goal_depth_checkbox = QCheckBox("Depth Limited")
        self.limit_goal_depth_checkbox.clicked.connect(self.limit_goal_depth_checkbox_changed)
        self.limit_goal_depth_checkbox.setChecked(False)
        # max depth
        max_depth_label = QLabel("Max Depth (ft)")
        self.goal_max_depth_dspinbox = QDoubleSpinBox()
        self.goal_max_depth_dspinbox.setKeyboardTracking(False)
        self.goal_max_depth_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.goal_max_depth_dspinbox.setRange(0, 200)
        self.goal_max_depth_dspinbox.setSingleStep(1)
        self.goal_max_depth_dspinbox.setValue(30)
        # shape
        self.goal_shape_options = [
            'Point',
            'Pillar'
        ]
        shape_label = QLabel("Shape")
        self.goal_shape_combo = QComboBox()
        self.goal_shape_combo.insertItems(0, self.goal_shape_options)
        self.goal_shape_combo.currentIndexChanged.connect(self.goal_shape_combo_changed)
        self.goal_shape_combo.setCurrentIndex(0)
        # scaling
        self.goal_scaling_options = [
            'Fixed', 
            'Dynamic'
        ]
        scaling_label = QLabel("Scaling")
        self.goal_scaling_combo = QComboBox()
        self.goal_scaling_combo.insertItems(0, self.goal_scaling_options)
        self.goal_scaling_combo.currentIndexChanged.connect(self.goal_scaling_combo_changed)
        self.goal_scaling_combo.setCurrentIndex(0)    
        # size
        size_label = QLabel("Size")
        self.goal_size_dspinbox = QDoubleSpinBox()
        self.goal_size_dspinbox.setKeyboardTracking(False)
        self.goal_size_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.goal_size_dspinbox.setRange(.01, 10)
        self.goal_size_dspinbox.setSingleStep(1)
        self.goal_size_dspinbox.setValue(1)
        # clip height
        self.clip_height_checkbox = QCheckBox("Clip Height")
        self.clip_height_checkbox.clicked.connect(self.gui_state_changed)
        self.clip_height_checkbox.setChecked(True)

        # layout
        goal_settings_layout = QGridLayout()
        goal_settings_layout.addWidget(visible_label,                   0, 0, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_visibility_combo,      0, 1, 1, 1)
        goal_settings_layout.addWidget(self.blink_checkbox,             0, 2, 1, 2, Qt.AlignRight)        
        goal_settings_layout.addWidget(self.limit_goal_depth_checkbox,  0, 4, 1, 2, Qt.AlignRight)
        goal_settings_layout.addWidget(self.show_occluded_goals_checkbox, 1, 0, 1, 2, Qt.AlignRight)
        goal_settings_layout.addWidget(blink_rate_label,                1, 2, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.blink_rate_dspinbox,        1, 3, 1, 1)
        goal_settings_layout.addWidget(max_depth_label,                 1, 4, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_max_depth_dspinbox,    1, 5, 1, 1)
        goal_settings_layout.addWidget(shape_label,                     2, 0, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_shape_combo,           2, 1, 1, 1)
        goal_settings_layout.addWidget(scaling_label,                   2, 2, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_scaling_combo,         2, 3, 1, 1)
        goal_settings_layout.addWidget(size_label,                      2, 4, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_size_dspinbox,         2, 5, 1, 1)
        goal_settings_layout.addWidget(self.clip_height_checkbox,       3, 0, 1, 2, Qt.AlignRight)
        goal_settings_group.setLayout(goal_settings_layout)

        # widget layout
        layout = QGridLayout()
        layout.addWidget(self.start_nav_button, 0, 0, 1, 1)
        layout.addWidget(self.stop_nav_button,  0, 1, 1, 1)
        layout.addWidget(self.close_map_button, 1, 0, 1, 2)
        layout.addWidget(goal_group,      2, 0, 1, 2)
        layout.addWidget(goal_settings_group,   3, 0, 1, 2)

        self.setLayout(layout)

        # configure linked widgets
        self.process_goal_scaling_combo_changed()
        self.process_limit_goal_depth_checkbox_changed()
        self.process_blink_checkbox_changed()
        self.process_goal_shape_combo_changed()

        self.widget_initialized = True


    #---------------------
    # Qt Slots
    #---------------------

    @pyqtSlot()
    def gui_state_changed(self):
        if self.widget_initialized:
            self.state_changed()

    @pyqtSlot()
    def goal_scaling_combo_changed(self):
        self.process_goal_scaling_combo_changed()
        self.gui_state_changed()

    @pyqtSlot()
    def limit_goal_depth_checkbox_changed(self):
        self.process_limit_goal_depth_checkbox_changed()
        self.gui_state_changed()

    @pyqtSlot()
    def blink_checkbox_changed(self):
        self.process_blink_checkbox_changed()
        self.gui_state_changed()

    @pyqtSlot()
    def goal_type_changed(self):
        if self.goal_type_combo.currentText() == 'Coordinate':
            self.goalCoordX_LineEdit.setEnabled(True)
            self.goalCoordY_LineEdit.setEnabled(True)
            self.set_goal_coord_button.setEnabled(True)
        else:
            self.goalCoordX_LineEdit.setEnabled(False)
            self.goalCoordY_LineEdit.setEnabled(False)
            self.set_goal_coord_button.setEnabled(False)    
        self.gui_state_changed()

    @pyqtSlot()
    def goal_shape_combo_changed(self):
        self.process_goal_shape_combo_changed()
        self.gui_state_changed()

    @pyqtSlot()
    def start_nav_clicked_callback(self):
        self.set_navigating(True)
        self.state_changed()

    @pyqtSlot()
    def stop_nav_clicked_callback(self):
        self.set_navigating(False)
        self.state_changed()

    @pyqtSlot()
    def close_map_clicked_callback(self):
        rospy.logdebug("NavControl::close_map_clicked_callback()")
        self.set_navigating(False)
        self.close_map()
        self.state_changed()
        rospy.logdebug(" return NavControl::close_map_clicked_callback()")

    @pyqtSlot()
    def set_goal_coord_button_callback(self):
        # Convert to a goal message
        msg = Point()
        msg.x = float(self.goalCoordX_LineEdit.text())
        msg.y = float(self.goalCoordY_LineEdit.text())
        msg.z = 0

        # Publish goals
        self.pub_goal_coordinate.publish(msg)



    ### ROS Callbacks

    def set_goal_coordinate_callback(self, msg: Point):
        self.goalCoordX_LineEdit.setText(f'{msg.x:.2f}')
        self.goalCoordY_LineEdit.setText(f'{msg.y:.2f}')



    ### Other Methods

    def process_goal_scaling_combo_changed(self):
        if self.goal_scaling_options[self.goal_scaling_combo.currentIndex()] == 'Fixed':

            # step by 1 for fixed projected size in pixels
            self.goal_size_dspinbox.setSingleStep(1)
            
            # round current value to whole number not smaller than 1
            value = max(1, round(self.goal_size_dspinbox.value()))
            self.goal_size_dspinbox.setValue(value)

        elif self.goal_scaling_options[self.goal_scaling_combo.currentIndex()] == 'Dynamic':
            
            # step by 0.1 for phyisical size in meters
            self.goal_size_dspinbox.setSingleStep(0.1)

        else:
            rospy.logerr("Invalid goal scaling option")

    def process_limit_goal_depth_checkbox_changed(self):
        if self.limit_goal_depth_checkbox.isChecked():
            self.goal_max_depth_dspinbox.setEnabled(True)
        else:
            self.goal_max_depth_dspinbox.setEnabled(False)

    def process_blink_checkbox_changed(self):
        if self.blink_checkbox.isChecked():
            self.blink_rate_dspinbox.setEnabled(True)
        else:
            self.blink_rate_dspinbox.setEnabled(False)

    def process_goal_shape_combo_changed(self):
        if self.goal_shape_options[self.goal_shape_combo.currentIndex()] == 'Point':
            self.clip_height_checkbox.setEnabled(False)
        elif self.goal_shape_options[self.goal_shape_combo.currentIndex()] == 'Pillar':
            self.clip_height_checkbox.setEnabled(True)
        else:
            rospy.logerr("Invalid goal shape option")


    def is_navigating(self):

        if self.start_nav_button.isEnabled():
            return False
        else:
            return True
        

    def is_map_closed(self):
        if self.close_map_button.isEnabled():
            return False
        else:
            return True


    def set_navigating(self, enable_nav):
        if enable_nav:
            self.start_nav_button.setEnabled(False)
            self.stop_nav_button.setEnabled(True)
            self.start_nav_button.setStyleSheet("")
            self.stop_nav_button.setStyleSheet("background-color : #bc5148")
        else:
            self.start_nav_button.setEnabled(True)
            self.stop_nav_button.setEnabled(False)
            self.start_nav_button.setStyleSheet("background-color : #85c88a")
            self.stop_nav_button.setStyleSheet("")


    def close_map(self):
        rospy.logdebug("NavControl::close_map()")
        self.close_map_button.setEnabled(False)
        self.close_map_button.setStyleSheet("background-color : #bc5148")
        rospy.logdebug(" return NavControl::close_map()")


    ### Widget Base Methods

    def set_state(self, settings: GUISettingsResponse):
        
        state_change = WidgetBase.set_state(self, settings)

        # nav state
        if settings.is_navigating != self.is_navigating():
            self.set_navigating(settings.is_navigating)
            state_change = True

        if settings.is_map_closed != self.is_map_closed():
            # map cannot be re-opened once closed
            # its functionality is for saving the map prior to shut-down
            # re-opening map requires restart of application
            # therefore, here we are only concerned about closing the map
            if self.is_map_closed() is False:
                self.set_navigating(False)
                self.close_map()
                state_change = True
            else:
                rospy.logerr("Error: map cannot be reopened after it is closed")

        # goal visibility
        if settings.goal_visibility != self.goal_visibility_options[self.goal_visibility_combo.currentIndex()]:
            try:
                index = self.goal_visibility_options.index(settings.goal_visibility)
                self.goal_visibility_combo.setCurrentIndex(index)
            except ValueError as e:
                rospy.logerr(traceback.format_exc())
            state_change = True

        # occlusion control
        if settings.show_occluded_goals != self.show_occluded_goals_checkbox.isChecked():
            self.show_occluded_goals_checkbox.setChecked(settings.show_occluded_goals)
            state_change = True

        # depth limit control
        if settings.limit_goal_visibility_depth != self.limit_goal_depth_checkbox.isChecked():
            self.limit_goal_depth_checkbox.setChecked(settings.limit_goal_visibility_depth)
            self.process_limit_goal_depth_checkbox_changed()
            state_change = True

        # max depth
        if settings.goal_max_depth_ft != self.goal_max_depth_dspinbox.value():
            self.goal_max_depth_dspinbox.setValue(settings.goal_max_depth_ft)
            state_change = True

        # goal type
        if settings.goal_type != self.goal_type_combo.currentText():
            self.goal_type_combo.setCurrentText(settings.goal_type)
            state_change = True

            if settings.goal_type == 'Coordinate':
                self.goalCoordX_LineEdit.setEnabled(True)
                self.goalCoordY_LineEdit.setEnabled(True)
                self.set_goal_coord_button.setEnabled(True)
            else:
                self.goalCoordX_LineEdit.setEnabled(False)
                self.goalCoordY_LineEdit.setEnabled(False)
                self.set_goal_coord_button.setEnabled(False)

        # goal shape
        if settings.goal_shape != self.goal_shape_options[self.goal_shape_combo.currentIndex()]:
            try:
                index = self.goal_shape_options.index(settings.goal_shape)
                self.goal_shape_combo.setCurrentIndex(index)
            except ValueError as e:
                rospy.logerr(traceback.format_exc())
            state_change = True

        # goal scaling
        if settings.goal_scaling != self.goal_scaling_options[self.goal_scaling_combo.currentIndex()]:
            try:
                index = self.goal_scaling_options.index(settings.goal_scaling)
                self.goal_scaling_combo.setCurrentIndex(index)
            except ValueError as e:
                rospy.logerr(traceback.format_exc())
            self.process_goal_scaling_combo_changed()
            state_change = True

        # goal size
        if settings.goal_size != self.goal_size_dspinbox.value():
            self.goal_size_dspinbox.setValue(settings.goal_size)
            state_change = True

        # goal blink enable
        if settings.goal_blink_enable != self.blink_checkbox.isChecked():
            self.blink_checkbox.setChecked(settings.goal_blink_enable)
            self.process_blink_checkbox_changed()
            state_change = True

        # goal blink rate
        if settings.goal_blink_rate != self.blink_rate_dspinbox.value():
            self.blink_rate_dspinbox.setValue(settings.goal_blink_rate)
            state_change = True            

        # goal elevation clipping
        if settings.goal_shape_elevation_clipping != self.clip_height_checkbox.isChecked():
            self.clip_height_checkbox.setChecked(settings.goal_shape_elevation_clipping)
            state_change = True

        # straight path override
        if settings.goal_straight_path_override != self.straight_path_override_checkbox.isChecked():
            self.straight_path_override_checkbox.setChecked(settings.goal_straight_path_override)
            state_change = True

        # goal reached distance
        if settings.goal_reached_distance != self.goal_reached_distance_dspinbox.value():
            self.goal_reached_distance_dspinbox.setValue(settings.goal_reached_distance)
            state_change = True            

        return state_change


    def get_state(self, settings):

        settings = WidgetBase.get_state(self, settings)
        
        # nav state
        settings.is_navigating = self.is_navigating()
        settings.is_map_closed = self.is_map_closed()

        # goal visibility
        settings.goal_visibility = self.goal_visibility_options[self.goal_visibility_combo.currentIndex()]
        # occlusion control
        settings.show_occluded_goals = self.show_occluded_goals_checkbox.isChecked()
        # visible depth control
        settings.limit_goal_visibility_depth = self.limit_goal_depth_checkbox.isChecked()
        # max depth
        settings.goal_max_depth_ft = self.goal_max_depth_dspinbox.value()
        # goal type
        settings.goal_type = self.goal_type_combo.currentText()
        # goal shape
        settings.goal_shape = self.goal_shape_options[self.goal_shape_combo.currentIndex()]
        # goal size
        settings.goal_size = self.goal_size_dspinbox.value()
        # goal scaling
        settings.goal_scaling = self.goal_scaling_options[self.goal_scaling_combo.currentIndex()]
        # goal blink enable
        settings.goal_blink_enable = self.blink_checkbox.isChecked()
        # goal blink rate
        settings.goal_blink_rate = self.blink_rate_dspinbox.value()
        # goal elevation clipping
        settings.goal_shape_elevation_clipping = self.clip_height_checkbox.isChecked()
        # straight path override
        settings.goal_straight_path_override = self.straight_path_override_checkbox.isChecked()
        # goal reached distance
        settings.goal_reached_distance = self.goal_reached_distance_dspinbox.value()

        return settings
