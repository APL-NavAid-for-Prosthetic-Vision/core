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
        QGroupBox.__init__(self, "Nav Control")

        self.experiment_tab = parent

        self.launched = False
        self.cnt = 0
        
        self.build_widget()

        # ROS publishers
        self.goals_publisher = rospy.Publisher("/goal_manager/goals", Goals, queue_size=1)
        self.plan_publisher = rospy.Publisher("/ugv/plan", Bool, queue_size=1)
        self.launch_publisher = rospy.Publisher("/ugv/launch", Bool, queue_size=1)


    def build_widget(self):

        # landmark visibility mode
        landmark_visibility_group = QGroupBox()
        landmark_visibility_group_layout = QGridLayout()
        landmark_visibility_label = QLabel("Landmark Visibility: ")
        self.visibility_all_radio = QRadioButton("All")
        self.visibility_all_radio.setChecked(True)
        self.visibility_all_radio.clicked.connect(self.visibility_all_clicked)
        self.visibility_target_radio = QRadioButton("Selected")
        self.visibility_target_radio.clicked.connect(self.visibility_target_clicked)
        self.visibility_none_radio = QRadioButton("None")
        self.visibility_none_radio.clicked.connect(self.visibility_none_clicked)
        landmark_visibility_group_layout.addWidget(landmark_visibility_label, 0, 0, 1, 1)
        landmark_visibility_group_layout.addWidget(self.visibility_all_radio, 0, 1, 1, 1)
        landmark_visibility_group_layout.addWidget(self.visibility_target_radio, 0, 2, 1, 1)
        landmark_visibility_group_layout.addWidget(self.visibility_none_radio, 0, 3, 1, 1)
        landmark_visibility_group.setLayout(landmark_visibility_group_layout)
        
        # path goal mode
        goal_select_group = QGroupBox()
        goal_select_group_layout = QGridLayout()
        goal_select_label = QLabel("Goal: ")
        self.goal_landmark_radio = QRadioButton("Landmark")
        self.goal_landmark_radio.clicked.connect(self.goal_landmark_clicked)
        self.goal_coordinate_radio = QRadioButton("Coordinate")
        self.goal_none_radio = QRadioButton("None")
        self.goal_none_radio.setChecked(True)
        goal_select_group_layout.addWidget(goal_select_label, 1, 0, 1, 1)
        goal_select_group_layout.addWidget(self.goal_landmark_radio, 1, 1, 1, 1)
        goal_select_group_layout.addWidget(self.goal_coordinate_radio, 1, 2, 1, 1)
        goal_select_group_layout.addWidget(self.goal_none_radio, 1, 3, 1, 1)
        goal_select_group.setLayout(goal_select_group_layout)

        # path goal coordinate
        self.coordinateX_label = QLabel("X Coordinate: ")
        self.coordinateY_label = QLabel("Y Coordinate: ")
        self.coordinateX_line_edit = QLineEdit("0")
        self.coordinateY_line_edit = QLineEdit("0")
        self.update_coordinates = QPushButton("Update Coordinates")
        self.update_coordinates.clicked.connect(self.update_goal_coordinates)

        # overall layout
        nav_control_layout = QGridLayout()
        nav_control_layout.addWidget(landmark_visibility_group, 0, 0, 1, 4)
        nav_control_layout.addWidget(goal_select_group, 1, 0, 1, 4)
        nav_control_layout.addWidget(self.coordinateX_label, 2, 0, 1, 1)
        nav_control_layout.addWidget(self.coordinateX_line_edit, 2, 1, 1, 1)
        nav_control_layout.addWidget(self.coordinateY_label, 3, 0, 1, 1)
        nav_control_layout.addWidget(self.coordinateY_line_edit, 3, 1, 1, 1)
        nav_control_layout.addWidget(self.update_coordinates, 4, 0, 1, 4)
        self.setLayout(nav_control_layout)


    def get_state(self, settings: GUISettingsRequest):
        """
        Update the settings argument with the state info of this widget
        """

        # propagate to widget children
        settings = WidgetBase.get_state(self, settings)

        # landmark visibility mode
        if self.visibility_all_radio.isChecked():
            settings.landmark_visibility = "all"
        elif self.visibility_target_radio.isChecked():
            settings.landmark_visibility = "selected"
        elif self.visibility_none_radio.isChecked():
            settings.landmark_visibility = "none"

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
        
        # landmark visibility
        if settings.landmark_visibility == "all":
            if not self.visibility_all_radio.isChecked():
                self.visibility_all_radio.setChecked(True)
                self.visibility_target_radio.setChecked(False)
                self.visibility_none_radio.setChecked(False)
                state_change = True
        elif settings.landmark_visibility == "selected":
            if not self.visibility_target_radio.isChecked():
                self.visibility_all_radio.setChecked(False)
                self.visibility_target_radio.setChecked(True)
                self.visibility_none_radio.setChecked(False)
                state_change = True
        elif settings.landmark_visibility == "none":
            if not self.visibility_none_radio.isChecked():
                self.visibility_all_radio.setChecked(False)
                self.visibility_target_radio.setChecked(False)
                self.visibility_none_radio.setChecked(True)
                state_change = True
        else:
            assert(False)

        return state_change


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


    #---------------------
    # Qt Slots
    #
    #  NOTE: the decorator @pyqtSlot() is optional, but is required in some cases
    #        and has the advantage of reducing the amount of memory used and is slightly faster
    #
    #---------------------

    #visibility clicked callback functions
    #sets the settings and calls the update settings service
    @pyqtSlot()
    def visibility_all_clicked(self):
        if self.visibility_all_radio.isChecked():
            self.state_changed()

    @pyqtSlot()
    def visibility_target_clicked(self):
        if self.visibility_target_radio.isChecked():
            self.state_changed()
    
    @pyqtSlot()
    def visibility_none_clicked(self):
        if self.visibility_none_radio.isChecked():
            self.state_changed()


    #goal settings clicked callback functions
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
