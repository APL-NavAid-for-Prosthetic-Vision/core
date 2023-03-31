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
        self.stop_nav_button.setEnabled(False)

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
        # layout
        goal_coord_layout = QGridLayout()
        goal_coord_layout.addWidget(self.goal_coord_label,      0, 0, 1, 1)
        goal_coord_layout.addWidget(self.goalCoordX_Label,      0, 1, 1, 1, Qt.AlignRight)
        goal_coord_layout.addWidget(self.goalCoordX_LineEdit,   0, 2, 1, 1)
        goal_coord_layout.addWidget(self.goalCoordY_Label,      0, 3, 1, 1, Qt.AlignRight)
        goal_coord_layout.addWidget(self.goalCoordY_LineEdit,   0, 4, 1, 1)
        goal_coord_layout.addWidget(self.set_goal_coord_button, 1, 0, 1, 5)
        goal_coord_group.setLayout(goal_coord_layout)        

        # Goal Settings Group
        goal_settings_group = QGroupBox("Goal Settings")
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
        # visible
        self.visible_checkbox = QCheckBox("Visible")
        self.visible_checkbox.clicked.connect(self.gui_state_changed)
        self.visible_checkbox.setChecked(True)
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
        goal_settings_layout.addWidget(goal_type_label,         0, 0, 1, 1)
        goal_settings_layout.addWidget(self.goal_type_combo,    0, 1, 1, 1)
        goal_settings_layout.addWidget(shape_label,             0, 2, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_shape_combo,   0, 3, 1, 1)
        goal_settings_layout.addWidget(self.visible_checkbox,   1, 0, 1, 1)
        goal_settings_layout.addWidget(self.blink_checkbox,     1, 1, 1, 1)
        goal_settings_layout.addWidget(blink_rate_label,        1, 2, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.blink_rate_dspinbox,1, 3, 1, 1)
        goal_settings_layout.addWidget(size_label,              2, 0, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_size_spinbox,  2, 1, 1, 1)
        goal_settings_layout.addWidget(scaling_label,           2, 2, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_scaling_combo, 2, 3, 1, 1)
        goal_settings_group.setLayout(goal_settings_layout)

        # widget layout
        layout = QGridLayout()
        layout.addWidget(self.start_nav_button, 0, 0, 1, 1)
        layout.addWidget(self.stop_nav_button,  0, 1, 1, 1)
        layout.addWidget(goal_coord_group,      2, 0, 1, 2)
        layout.addWidget(goal_settings_group,   3, 0, 1, 2)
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

    def set_navigating(self, enable_nav):
        rospy.logdebug("NavControl::set_navigating()")
        if enable_nav:
            self.start_nav_button.setEnabled(False)
            self.stop_nav_button.setEnabled(True)
        else:
            self.start_nav_button.setEnabled(True)
            self.stop_nav_button.setEnabled(False)
        rospy.logdebug(" return NavControl::set_navigating()")


    ### Widget Base Methods

    def set_state(self, settings):
        
        rospy.logdebug("NavControl::set_state()")
        state_change = WidgetBase.set_state(self, settings)

        # nav state
        if settings.is_navigating != self.is_navigating():
            self.set_navigating(settings.is_navigating)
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

        # goal visibility
        if settings.goal_visibility != self.visible_checkbox.isChecked():
            self.visible_checkbox.setChecked(settings.goal_visibility)
            state_change = True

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

        # goal type
        settings.goal_type = self.goal_type_combo.currentText()
        # goal visibility
        settings.goal_visibility = self.visible_checkbox.isChecked()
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

        rospy.logdebug("return NavControl::set_state()")

        return settings
