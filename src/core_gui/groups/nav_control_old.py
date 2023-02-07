import time

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import rospy
from ugv_msgs.msg import Goal, Goals
from std_msgs.msg import Bool

from core.srv import GUISettingsRequest
from widget_base import WidgetBase


class NavControl(WidgetBase, QGroupBox):
    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Navigation Control")

        self.experiment_tab = parent

        self.launched = False
        self.cnt = 0
        
        self.build_widget()

        # ROS publishers
        self.goals_publisher = rospy.Publisher("/goal_manager/goals", Goals, queue_size=1)
        self.plan_publisher = rospy.Publisher("/ugv/plan", Bool, queue_size=1)
        self.launch_publisher = rospy.Publisher("/ugv/launch", Bool, queue_size=1)


    def build_widget(self):

        # start nav button
        self.start_nav_button = QPushButton("Start Nav")
        self.start_nav_button.clicked.connect(self.start_nav_clicked_callback)     
        # stop nav button
        self.stop_nav_button = QPushButton("Stop Nav")
        self.stop_nav_button.clicked.connect(self.stop_nav_clicked_callback)
        self.stop_nav_button.setEnabled(False)

        # Nav goal mode
        # self.nav_goal_options = [            
        #     'Waypoint',
        #     'Landmark',
        #     'Coordinate',
        #     'None'
        # ]
        # nav_goal_label = QLabel("Nav Goal:")
        # self.nav_goal_combo = QComboBox()
        # self.nav_goal_combo.insertItems(0, self.nav_goal_options)
        # self.nav_goal_combo.currentIndexChanged.connect(self.gui_state_changed)
        # self.nav_goal_combo.setCurrentIndex(0)

        nav_goal_label = QLabel("Goal: ")
        self.goal_landmark_radio = QRadioButton("Landmark")
        self.goal_landmark_radio.clicked.connect(self.goal_landmark_clicked)
        self.goal_coordinate_radio = QRadioButton("Coordinate")
        self.goal_none_radio = QRadioButton("None")
        self.goal_none_radio.setChecked(True)
        goal_select_group_layout = QHBoxLayout()
        goal_select_group_layout.addWidget(nav_goal_label)
        goal_select_group_layout.addWidget(self.goal_landmark_radio)
        goal_select_group_layout.addWidget(self.goal_coordinate_radio)
        goal_select_group_layout.addWidget(self.goal_none_radio)
        goal_select_group = QGroupBox()
        goal_select_group.setLayout(goal_select_group_layout)

        # Nav goal coordinate
        self.coordinateX_label = QLabel("X Coordinate: ")
        self.coordinateY_label = QLabel("Y Coordinate: ")
        self.coordinateX_line_edit = QLineEdit("0")
        self.coordinateY_line_edit = QLineEdit("0")
        self.update_coordinates = QPushButton("Update Coordinates")
        self.update_coordinates.clicked.connect(self.update_goal_coordinates)

        # overall layout
        nav_control_layout = QGridLayout()
        nav_control_layout.addWidget(self.start_nav_button,         0, 0, 1, 2)
        nav_control_layout.addWidget(self.stop_nav_button,          0, 2, 1, 2)
        nav_control_layout.addWidget(goal_select_group,             1, 0, 1, 4)
        nav_control_layout.addWidget(self.coordinateX_label,        2, 0, 1, 1)
        nav_control_layout.addWidget(self.coordinateX_line_edit,    2, 1, 1, 1)
        nav_control_layout.addWidget(self.coordinateY_label,        2, 2, 1, 1)
        nav_control_layout.addWidget(self.coordinateY_line_edit,    2, 3, 1, 1)
        nav_control_layout.addWidget(self.update_coordinates,       4, 0, 1, 4)
        nav_control_layout.setAlignment(Qt.AlignTop)
        self.setLayout(nav_control_layout)


    ### GUI Callbacks

    #---------------------
    # Qt Slots
    #
    #  NOTE: the decorator @pyqtSlot() is optional, but is required in some cases
    #        and has the advantage of reducing the amount of memory used and is slightly faster
    #
    #---------------------

    def start_nav_clicked_callback(self):
        self.set_navigating(True)
        self.state_changed()


    def stop_nav_clicked_callback(self):
        self.set_navigating(False)
        self.state_changed()


    # goal settings clicked callback functions
    @pyqtSlot()
    def goal_landmark_clicked(self):
        if self.goal_landmark_radio.isChecked():
            self.set_goal()

    @pyqtSlot()
    def update_goal_coordinates(self):
         # Convert to a goal message

        if not self.goal_coordinate_radio.isChecked():
            return
        
        goal = Goal()
        goal.target_id = "navmap" + str(self.cnt)
        self.cnt = self.cnt + 1
        goal.pose.pose.position.x = float(self.coordinateX_line_edit.text())
        goal.pose.pose.position.y = float(self.coordinateY_line_edit.text())
        goal.pose.pose.position.z = 0
        goal.pose.pose.orientation.x = 0
        goal.pose.pose.orientation.y = 0
        goal.pose.pose.orientation.z = 0
        goal.pose.pose.orientation.w = 1.0
        goal.velocity = 0.0
        goal.pause_time = 1.0

        # Add to goals
        goals = Goals()
        goals.platform_name = "device_base"
        execute_all_goals = False
        goals.goals.append(goal)

        # Publish goals
        self.goals_publisher.publish(goals)

        # Publish plan and launch signals
        if not self.launched:
            plan = Bool()
            plan.data = True
            self.plan_publisher.publish(plan)
            time.sleep(0.5)
            launch = Bool()
            launch.data = True
            self.launch_publisher.publish(launch)
            self.launched = True


    ### Other Methods

    def set_goal(self, item=None):
        
        if len(self.experiment_tab.landmark_selector.widget_list.selectedItems()) == 0:
            return
        if item is None:
            item = self.experiment_tab.landmark_selector.widget_list.currentItem()
        
        print(f"curr item {item}")
        landmark = self.experiment_tab.landmark_selector.landmarks[item.landmarkId]

        goal = Goal()
        goal.target_id = "aruco" + str(landmark.landmarkId)
        self.cnt = self.cnt + 1
        goal.pose.pose.position.x = float(landmark.landmarkPose_WorldCoords.translation.x)
        goal.pose.pose.position.y = float(landmark.landmarkPose_WorldCoords.translation.y)
        goal.pose.pose.position.z = float(landmark.landmarkPose_WorldCoords.translation.z)
        goal.pose.pose.orientation.x = float(landmark.landmarkPose_WorldCoords.rotation.x)
        goal.pose.pose.orientation.y = float(landmark.landmarkPose_WorldCoords.rotation.y)
        goal.pose.pose.orientation.z = float(landmark.landmarkPose_WorldCoords.rotation.z)
        goal.pose.pose.orientation.w = float(landmark.landmarkPose_WorldCoords.rotation.w)
        goal.velocity = 0.0
        goal.pause_time = 1.0

        # Add to goals
        goals = Goals()
        goals.platform_name = "device_base"
        execute_all_goals = False
        goals.goals.append(goal)

        # Publish goals
        self.goals_publisher.publish(goals)

        # Publish plan and launch signals
        if not self.launched:
            plan = Bool()
            plan.data = True
            self.plan_publisher.publish(plan)
            time.sleep(0.5)
            launch = Bool()
            launch.data = True
            self.launch_publisher.publish(launch)
            self.launched = True

    def is_navigating(self):

        if self.start_nav_button.isEnabled():
            return False
        else:
            return True

    def set_navigating(self, enable_nav):
        
        if enable_nav:
            self.start_nav_button.setEnabled(False)
            self.stop_nav_button.setEnabled(True)
        else:
            self.start_nav_button.setEnabled(True)
            self.stop_nav_button.setEnabled(False)


    ### Widget Base Methods

    def get_state(self, settings: GUISettingsRequest):
        """
        Update the settings argument with the state info of this widget
        """

        # propagate to widget children
        settings = WidgetBase.get_state(self, settings)

        # nav state
        settings.is_navigating = self.is_navigating()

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
        
        # nav state
        if settings.is_navigating != self.is_navigating():
            self.set_navigating(settings.is_navigating)
            state_change = True

        return state_change
