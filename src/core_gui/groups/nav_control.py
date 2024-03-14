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
#from core.msg import Waypoints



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

        # Goal Coordinate Group
        goal_coord_group = QGroupBox()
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
        # layout
        goal_coord_layout = QGridLayout()
        goal_coord_layout.addWidget(goal_type_label,            0, 0, 1, 1)
        goal_coord_layout.addWidget(self.goal_type_combo,       0, 1, 1, 2)
        goal_coord_layout.addWidget(self.set_goal_coord_button, 0, 4, 1, 2)
        goal_coord_layout.addWidget(self.goal_coord_label,      1, 0, 1, 1)
        goal_coord_layout.addWidget(self.goalCoordX_Label,      1, 1, 1, 1, Qt.AlignRight)
        goal_coord_layout.addWidget(self.goalCoordX_LineEdit,   1, 2, 1, 1)
        goal_coord_layout.addWidget(self.goalCoordY_Label,      1, 3, 1, 1, Qt.AlignRight)
        goal_coord_layout.addWidget(self.goalCoordY_LineEdit,   1, 4, 1, 1)
        goal_coord_group.setLayout(goal_coord_layout)        

        # Goal Visibility Group
        goal_visibility_group = QGroupBox("Goal Visibility")
        # visible
        self.goal_visible_checkbox = QCheckBox("Visible")
        self.goal_visible_checkbox.clicked.connect(self.gui_state_changed)
        self.goal_visible_checkbox.setChecked(True)
        # occlusion control
        self.show_occluded_goals_checkbox = QCheckBox("Show Occluded")
        self.show_occluded_goals_checkbox.clicked.connect(self.gui_state_changed)
        self.show_occluded_goals_checkbox.setChecked(False)
        # visible depth control
        self.limit_goal_visibility_depth_checkbox = QCheckBox("Depth Limit")
        self.limit_goal_visibility_depth_checkbox.clicked.connect(self.gui_state_changed)
        self.limit_goal_visibility_depth_checkbox.setChecked(False)
        # visible_type
        self.show_goal_waypoint_radio = QRadioButton("Waypoint")
        self.show_goal_final_radio = QRadioButton("Final Goal")
        self.show_goal_path_radio = QRadioButton("Path")
        self.show_goal_waypoint_radio.clicked.connect(self.show_goal_waypoint_radio_clicked)
        self.show_goal_final_radio.clicked.connect(self.show_goal_final_radio_clicked)
        self.show_goal_path_radio.clicked.connect(self.show_goal_path_radio_clicked)
        self.show_goal_waypoint_radio.setChecked(True)
        show_goal_type_layout = QHBoxLayout()
        show_goal_type_layout.addWidget(self.show_goal_waypoint_radio)
        show_goal_type_layout.addWidget(self.show_goal_final_radio)
        show_goal_type_layout.addWidget(self.show_goal_path_radio)
        show_goal_type_group = QGroupBox()
        show_goal_type_group.setLayout(show_goal_type_layout)
        # layout
        goal_visibility_layout = QGridLayout()
        goal_visibility_layout.addWidget(self.goal_visible_checkbox,                0, 0, 1, 1)
        goal_visibility_layout.addWidget(self.show_occluded_goals_checkbox,         0, 1, 1, 1)
        goal_visibility_layout.addWidget(self.limit_goal_visibility_depth_checkbox,    0, 2, 1, 1)
        goal_visibility_layout.addWidget(show_goal_type_group,                      1, 0, 1, 3)
        goal_visibility_group.setLayout(goal_visibility_layout)

        # Goal Settings Group
        goal_settings_group = QGroupBox("Goal Settings")
        # shape
        self.goal_shape_options = [
            'Point',
            'Pillar'
        ]
        shape_label = QLabel("Shape")
        self.goal_shape_combo = QComboBox()
        self.goal_shape_combo.insertItems(0, self.goal_shape_options)
        self.goal_shape_combo.currentIndexChanged.connect(self.gui_state_changed)
        self.goal_shape_combo.setCurrentIndex(0)
        # blink
        self.blink_checkbox = QCheckBox("Blink")
        self.blink_checkbox.clicked.connect(self.gui_state_changed)
        self.blink_checkbox.setChecked(True)
        # blink rate
        blink_rate_label = QLabel("Blink (Hz)")
        self.blink_rate_dspinbox = QDoubleSpinBox()
        self.blink_rate_dspinbox.setKeyboardTracking(False)
        self.blink_rate_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.blink_rate_dspinbox.setRange(0.1, 5.)
        self.blink_rate_dspinbox.setSingleStep(0.1)
        self.blink_rate_dspinbox.setValue(1.0)
        # size
        size_label = QLabel("Size")
        self.goal_size_spinbox = QSpinBox()
        self.goal_size_spinbox.setKeyboardTracking(False)
        self.goal_size_spinbox.valueChanged.connect(self.gui_state_changed)
        self.goal_size_spinbox.setMaximum(30.)
        self.goal_size_spinbox.setMinimum(1.)
        self.goal_size_spinbox.setSingleStep(1.)
        self.goal_size_spinbox.setValue(1.)
        # scaling
        self.goal_scaling_options = [
            'Fixed', 
            'Dynamic'
        ]
        scaling_label = QLabel("Scaling")
        self.goal_scaling_combo = QComboBox()
        self.goal_scaling_combo.insertItems(0, self.goal_scaling_options)
        self.goal_scaling_combo.currentIndexChanged.connect(self.gui_state_changed)
        self.goal_scaling_combo.setCurrentIndex(0)    
        # layout
        goal_settings_layout = QGridLayout()
        goal_settings_layout.addWidget(shape_label,                 0, 0, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_shape_combo,       0, 1, 1, 1)
        goal_settings_layout.addWidget(size_label,                  0, 3, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_size_spinbox,      0, 4, 1, 1)
        goal_settings_layout.addWidget(scaling_label,               1, 0, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_scaling_combo,     1, 1, 1, 1)
        goal_settings_layout.addWidget(self.blink_checkbox,         1, 2, 1, 1, Qt.AlignCenter)
        goal_settings_layout.addWidget(blink_rate_label,            1, 3, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.blink_rate_dspinbox,    1, 4, 1, 1)
        goal_settings_group.setLayout(goal_settings_layout)

        # widget layout
        layout = QGridLayout()
        layout.addWidget(self.close_map_button, 0, 1, 1, 1)
        layout.addWidget(self.start_nav_button, 1, 0, 1, 1)
        layout.addWidget(self.stop_nav_button,  1, 1, 1, 1)
        layout.addWidget(goal_coord_group,      2, 0, 1, 2)
        layout.addWidget(goal_visibility_group, 3, 0, 1, 2)
        layout.addWidget(goal_settings_group,   4, 0, 1, 2)
        self.setLayout(layout)

        self.widget_initialized = True


    #---------------------
    # Qt Slots
    #---------------------

    @pyqtSlot()
    def gui_state_changed(self):
        rospy.logdebug("NavControl::gui_state_changed()")
        if self.widget_initialized:
            self.state_changed()
        rospy.logdebug("return NavControl::gui_state_changed()")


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
        
        if self.widget_initialized:
            self.gui_state_changed()

    def show_goal_final_radio_clicked(self):
        if self.widget_initialized and self.show_goal_final_radio.isChecked():
            self.state_changed()

    def show_goal_waypoint_radio_clicked(self):
        if self.widget_initialized and self.show_goal_waypoint_radio.isChecked():
            self.state_changed()

    def show_goal_path_radio_clicked(self):
        if self.widget_initialized and self.show_goal_path_radio.isChecked():
            self.state_changed()


    ### ROS Callbacks

    def set_goal_coordinate_callback(self, msg: Point):
        rospy.logdebug("NavControl::set_goal_coordinate_callback()")
        self.goalCoordX_LineEdit.setText(f'{msg.x:.2f}')
        self.goalCoordY_LineEdit.setText(f'{msg.y:.2f}')
        rospy.logdebug(" return NavControl::set_goal_coordinate_callback()")


    ### GUI Callbacks

    def start_nav_clicked_callback(self):
        rospy.logdebug("NavControl::start_nav_clicked_callback()")
        self.set_navigating(True)
        self.state_changed()
        rospy.logdebug(" return NavControl::start_nav_clicked_callback()")


    def stop_nav_clicked_callback(self):
        rospy.logdebug("NavControl::stop_nav_clicked_callback()")
        self.set_navigating(False)
        self.state_changed()
        rospy.logdebug(" return NavControl::stop_nav_clicked_callback()")


    def close_map_clicked_callback(self):
        rospy.logdebug("NavControl::close_map_clicked_callback()")
        self.set_navigating(False)
        self.close_map()
        self.state_changed()
        rospy.logdebug(" return NavControl::close_map_clicked_callback()")


    def set_goal_coord_button_callback(self):
        # Convert to a goal message
        rospy.logdebug("NavControl::set_goal_coord_button_callback()")
        msg = Point()
        msg.x = float(self.goalCoordX_LineEdit.text())
        msg.y = float(self.goalCoordY_LineEdit.text())
        msg.z = 0

        # Publish goals
        self.pub_goal_coordinate.publish(msg)
        rospy.logdebug(" return NavControl::set_goal_coord_button_callback()")


    ### Other Methods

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
        rospy.logdebug("NavControl::set_navigating()")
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
        rospy.logdebug(" return NavControl::set_navigating()")


    def close_map(self):
        rospy.logdebug("NavControl::close_map()")
        self.close_map_button.setEnabled(False)
        self.close_map_button.setStyleSheet("background-color : #bc5148")
        rospy.logdebug(" return NavControl::close_map()")


    ### Widget Base Methods

    def state_changed(self):
        """
        This method should be called whenever a GUI value has been changed
        by the user. Widgets should handle this event by calling the state changed
        method of their parent such that the state change passes up the widget
        chain to the top-level GUI window which then handles the state change.
        """

        # enable/disable the show waypoint option for show goal mode depending 
        # on whether waypoint is the active navigation mode
        if self.goal_type_combo.currentText() == 'Waypoint':
            # enalbe show waypoint option
            self.show_goal_waypoint_radio.setEnabled(True)
        else:
            # change the show goal mode if waypoint is the current selection
            if self.show_goal_waypoint_radio.isChecked():
                self.show_goal_waypoint_radio.setChecked(False)
                self.show_goal_final_radio.setChecked(True)
            # disable show waypoint option
            self.show_goal_waypoint_radio.setEnabled(False)

        # call base class method
        WidgetBase.state_changed(self)


    def set_state(self, settings):
        
        rospy.logdebug("NavControl::set_state()")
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
        if settings.goal_visibility != self.goal_visible_checkbox.isChecked():
            self.goal_visible_checkbox.setChecked(settings.goal_visibility)
            state_change = True
        # occlusion control
        if settings.show_occluded_goals != self.show_occluded_goals_checkbox.isChecked():
            self.show_occluded_goals_checkbox.setChecked(settings.show_occluded_goals)
            state_change = True
        # visible depth control
        if settings.limit_goal_visibility_depth != self.limit_goal_visibility_depth_checkbox.isChecked():
            self.limit_goal_visibility_depth_checkbox.setChecked(settings.limit_goal_visibility_depth)
            state_change = True
        # show goal mode
        if settings.goal_visibility_mode == "Waypoint" and not self.show_goal_waypoint_radio.isChecked():
            self.show_goal_waypoint_radio.setChecked(True)
            state_change = True
        elif settings.goal_visibility_mode == "FinalGoal" and not self.show_goal_final_radio.isChecked():
            self.show_goal_final_radio.setChecked(True)
            state_change = True
        elif settings.goal_visibility_mode == "Path" and not self.show_goal_path_radio.isChecked():
            self.show_goal_path_radio.setChecked(True)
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

        # goal size
        if settings.goal_size != self.goal_size_spinbox.value():
            self.goal_size_spinbox.setValue(settings.goal_size)
            state_change = True

        # goal shape
        if settings.goal_scaling != self.goal_scaling_options[self.goal_scaling_combo.currentIndex()]:
            try:
                index = self.goal_scaling_options.index(settings.goal_scaling)
                self.goal_scaling_combo.setCurrentIndex(index)
            except ValueError as e:
                rospy.logerr(traceback.format_exc())
            state_change = True

        # goal blink enable
        if settings.goal_blink_enable != self.blink_checkbox.isChecked():
            self.blink_checkbox.setChecked(settings.goal_blink_enable)
            state_change = True

        # goal blink rate
        if settings.goal_blink_rate != self.blink_rate_dspinbox.value():
            self.blink_rate_dspinbox.setValue(settings.goal_blink_rate)
            state_change = True

        rospy.logdebug("return NavControl::set_state()")
        return state_change


    def get_state(self, settings):

        rospy.logdebug("NavControl::get_state()")

        settings = WidgetBase.get_state(self, settings)
        
        # nav state
        settings.is_navigating = self.is_navigating()
        settings.is_map_closed = self.is_map_closed()

        # goal visibility
        settings.goal_visibility = self.goal_visible_checkbox.isChecked()
        # occlusion control
        settings.show_occluded_goals = self.show_occluded_goals_checkbox.isChecked()
        # visible depth control
        settings.limit_goal_visibility_depth = self.limit_goal_visibility_depth_checkbox.isChecked()
        # show goal mode
        if self.show_goal_waypoint_radio.isChecked():
            settings.goal_visibility_mode = "Waypoint"
        elif self.show_goal_final_radio.isChecked():
            settings.goal_visibility_mode = "FinalGoal"
        elif self.show_goal_path_radio.isChecked():
            settings.goal_visibility_mode = "Path"

        # goal type
        settings.goal_type = self.goal_type_combo.currentText()
        # goal shape
        settings.goal_shape = self.goal_shape_options[self.goal_shape_combo.currentIndex()]
        # goal size
        settings.goal_size = self.goal_size_spinbox.value()
        # goal scaling
        settings.goal_scaling = self.goal_scaling_options[self.goal_scaling_combo.currentIndex()]
        # goal blink enable
        settings.goal_blink_enable = self.blink_checkbox.isChecked()
        # goal blink rate
        settings.goal_blink_rate = self.blink_rate_dspinbox.value()

        rospy.logdebug("return NavControl::get_state()")

        return settings
