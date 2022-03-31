# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *
from ugv_msgs.msg import Goal, Goals
import rospy
from std_msgs.msg import Bool
import time
from rtabmap_ros.msg import Landmark

class GoalSettings(QGroupBox):
    def __init__(self, tab):

        super().__init__("Feedback Settings")
        self.experiment_tab = tab

        self.launched = False
        self.cnt = 0 

        # ROS publishers
        self.goals_publisher = rospy.Publisher("/goal_manager/goals", Goals, queue_size=1)
        self.plan_publisher = rospy.Publisher("/ugv/plan", Bool, queue_size=1)
        self.launch_publisher = rospy.Publisher("/ugv/launch", Bool, queue_size=1)


        goal_settings_layout = QGridLayout()

        landmark_visibility_group = QGroupBox()
        landmark_visibility_group_layout = QGridLayout()
        landmark_visibility_label = QLabel("Landmark Visibility: ")
        self.visibility_all_radio = QRadioButton("All")
        self.visibility_all_radio.setChecked(True)
        self.visibility_all_radio.toggled.connect(self.visibility_all_toggled)
        self.visibility_target_radio = QRadioButton("Selected")
        self.visibility_target_radio.toggled.connect(self.visibility_target_toggled)
        self.visibility_none_radio = QRadioButton("None")
        self.visibility_none_radio.toggled.connect(self.visibility_none_toggled)
        landmark_visibility_group_layout.addWidget(landmark_visibility_label, 0, 0, 1, 1)
        landmark_visibility_group_layout.addWidget(self.visibility_all_radio, 0, 1, 1, 1)
        landmark_visibility_group_layout.addWidget(self.visibility_target_radio, 0, 2, 1, 1)
        landmark_visibility_group_layout.addWidget(self.visibility_none_radio, 0, 3, 1, 1)
        landmark_visibility_group.setLayout(landmark_visibility_group_layout)
        
        goal_select_group = QGroupBox()
        goal_select_group_layout = QGridLayout()
        goal_select_label = QLabel("Goal: ")
        self.goal_landmark_radio = QRadioButton("Landmark")
        self.goal_landmark_radio.toggled.connect(self.goal_landmark_toggled)
        self.goal_coordinate_radio = QRadioButton("Coordinate")
        self.goal_none_radio = QRadioButton("None")
        self.goal_none_radio.setChecked(True)
        goal_select_group_layout.addWidget(goal_select_label, 1, 0, 1, 1)
        goal_select_group_layout.addWidget(self.goal_landmark_radio, 1, 1, 1, 1)
        goal_select_group_layout.addWidget(self.goal_coordinate_radio, 1, 2, 1, 1)
        goal_select_group_layout.addWidget(self.goal_none_radio, 1, 3, 1, 1)
        goal_select_group.setLayout(goal_select_group_layout)

        haptics_mode_group = QGroupBox()
        haptics_mode_group_layout = QGridLayout()
        self.haptics_mode_label = QLabel("Haptics Mode: ")
        self.haptics_mode_target_radio = QRadioButton("Target")
        self.haptics_mode_target_radio.setChecked(True)
        self.haptics_mode_target_radio.toggled.connect(self.haptics_target_toggled)
        self.haptics_mode_path_radio = QRadioButton("Path")
        self.haptics_mode_path_radio.toggled.connect(self.haptics_path_toggled)
        haptics_mode_group_layout.addWidget(self.haptics_mode_label, 0, 0, 1, 1)
        haptics_mode_group_layout.addWidget(self.haptics_mode_target_radio, 0, 1, 1, 1)
        haptics_mode_group_layout.addWidget(self.haptics_mode_path_radio, 0, 2, 1, 1)
        haptics_mode_group.setLayout(haptics_mode_group_layout)

        self.coordinateX_label = QLabel("X Coordinate: ")
        self.coordinateY_label = QLabel("Y Coordinate: ")
        self.coordinateX_line_edit = QLineEdit("0")
        self.coordinateY_line_edit = QLineEdit("0")
        self.update_coordinates = QPushButton("Update Coordinates")
        self.update_coordinates.clicked.connect(self.update_goal_coordinates)

        goal_settings_layout.addWidget(landmark_visibility_group, 0, 0, 1, 4)
        goal_settings_layout.addWidget(goal_select_group, 1, 0, 1, 4)
        goal_settings_layout.addWidget(haptics_mode_group, 2, 0, 1, 4)
        goal_settings_layout.addWidget(self.coordinateX_label, 3, 0, 1, 1)
        goal_settings_layout.addWidget(self.coordinateX_line_edit, 3, 1, 1, 1)
        goal_settings_layout.addWidget(self.coordinateY_label, 4, 0, 1, 1)
        goal_settings_layout.addWidget(self.coordinateY_line_edit, 4, 1, 1, 1)
        goal_settings_layout.addWidget(self.update_coordinates, 5, 0, 1, 4)
        self.setLayout(goal_settings_layout)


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

    #visibility toggled callback functions
    #sets the settings and calls the update settings service
    def visibility_all_toggled(self):
        if self.visibility_all_radio.isChecked():
            self.experiment_tab.gui_window.settings_tab.landmark_visibility = 'all'
            self.experiment_tab.gui_window.settings_tab.updateSettings()

    def visibility_target_toggled(self):
        if self.visibility_target_radio.isChecked():
            self.experiment_tab.gui_window.settings_tab.landmark_visibility = 'selected'
            self.experiment_tab.gui_window.settings_tab.updateSettings()
    
    def visibility_none_toggled(self):
        if self.visibility_none_radio.isChecked():
            self.experiment_tab.gui_window.settings_tab.landmark_visibility = 'none'
            self.experiment_tab.gui_window.settings_tab.updateSettings()


    #goal settings toggled callback functions
    def goal_landmark_toggled(self):
        if self.goal_landmark_radio.isChecked():
            self.set_goal()

    #haptics settings toggled callback functions
    def haptics_target_toggled(self):
        if self.haptics_mode_target_radio.isChecked():
            self.experiment_tab.gui_window.settings_tab.haptic_path = False
            self.experiment_tab.gui_window.settings_tab.updateSettings()

    def haptics_path_toggled(self):
        if self.haptics_mode_path_radio.isChecked():
            self.experiment_tab.gui_window.settings_tab.haptic_path = True
            self.experiment_tab.gui_window.settings_tab.updateSettings()

    def set_goal(self, item=None):
        
        if len(self.experiment_tab.landmark_win.widget_list.selectedItems()) == 0:
            return
        if item is None:
            item = self.experiment_tab.landmark_win.widget_list.currentItem()
        
        print(f"curr item {item}")
        landmark = self.experiment_tab.landmark_win.landmarks[item.landmarkId]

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