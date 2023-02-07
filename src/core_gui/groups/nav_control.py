# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import os
import rospy
import traceback

# ROS
from std_msgs.msg import Int32

# custom modules
from rtabmap_ros.srv import *
from rtabmap_ros.msg import Landmark, Landmarks
from widget_base import WidgetBase
from core.msg import NavGoals



################################################################################
# Group for frame sequence window
################################################################################
class NavControl(WidgetBase, QGroupBox):

    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Waypoint Control")

        self.build_widget()

        self.current_waypoint_index = None

        # ROS publishers 
        self.pub_nav_goals = rospy.Publisher("/core_gui/set_nav_goals", NavGoals, queue_size=1)

        # ROS subscribers
        rospy.Subscriber("/core/set_nav_goals", NavGoals, self.set_nav_goals_callback)


    def build_widget(self):

        # start nav button
        self.start_nav_button = QPushButton("Start Nav")
        self.start_nav_button.clicked.connect(self.start_nav_clicked_callback)     
        # stop nav button
        self.stop_nav_button = QPushButton("Stop Nav")
        self.stop_nav_button.clicked.connect(self.stop_nav_clicked_callback)
        self.stop_nav_button.setEnabled(False)

        # Goal Coordinate Group
        self.goal_coord_label = QLabel("Goal Coord ")
        self.coordinateX_label = QLabel("X: ")
        self.coordinateY_label = QLabel("Y: ")
        self.coordinateX_line_edit = QLineEdit("0")
        self.coordinateX_line_edit.setSingleStep(0.5)
        self.coordinateY_line_edit = QLineEdit("0")
        self.coordinateY_line_edit.setSingleStep(0.5)
        self.set_coord_button = QPushButton("Set Coord")
        self.set_coord_button.clicked.connect(self.set_coord_button_callback)
        self.set_coord_button.setEnabled(False)
        # layout
        goal_coord_layout = QGridLayout()
        goal_coord_layout.addWidget(self.goal_coord_label,         0, 0, 1, 1)
        goal_coord_layout.addWidget(self.coordinateX_label,        0, 1, 1, 1, Qt.AlignRight)
        goal_coord_layout.addWidget(self.coordinateX_line_edit,    0, 2, 1, 1)
        goal_coord_layout.addWidget(self.coordinateY_label,        0, 3, 1, 1, Qt.AlignRight)
        goal_coord_layout.addWidget(self.coordinateY_line_edit,    0, 4, 1, 1)
        goal_coord_layout.addWidget(self.set_coord_button,         1, 0, 1, 5)        

        # initialized variable prevents sending GUI state changes for value initialization
        # while building GUI
        self.widget_initialized = False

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
        self.goal_type_combo.currentIndexChanged.connect(self.gui_state_changed)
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
        blink_rate_label = QLabel("Rate (Hz)")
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
        self.goal_size_spinbox.setMaximum(3.)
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
        goal_settings_layout.addWidget(self.goal_type_label,    0, 0, 1, 2)
        goal_settings_layout.addWidget(self.goal_type_combo,    0, 0, 1, 2)
        goal_settings_layout.addWidget(self.visible_checkbox,   1, 0, 1, 2)
        goal_settings_layout.addWidget(shape_label,             1, 2, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_shape_combo,   1, 3, 1, 1)
        goal_settings_layout.addWidget(self.blink_checkbox,     2, 0, 1, 2)
        goal_settings_layout.addWidget(blink_rate_label,        2, 2, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.blink_rate_dspinbox,2, 3, 1, 1)
        goal_settings_layout.addWidget(size_label,              3, 0, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_size_spinbox,  3, 1, 1, 1)
        goal_settings_layout.addWidget(scaling_label,           3, 2, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_scaling_combo, 3, 3, 1, 1)
        goal_settings_group.setLayout(goal_settings_layout)

        # Waypoint Selector Group
        waypoint_selector_group = QGroupBox("Waypoint Selector")
        # clear goals button
        clear_button = QPushButton("Clear All")
        clear_button.clicked.connect(self.clear_all_clicked_callback)     
        # delete goal button
        delete_button = QPushButton("Clear Selected")
        delete_button.clicked.connect(self.clear_selected_clicked_callback)        
        # rename widget
        self.goal_line_edit = QLineEdit("")
        rename_button = QPushButton("Rename")
        rename_button.clicked.connect(self.rename_clicked_callback)
        # selector widget
        self.waypoint_list = QListWidget()
        self.waypoint_list.setIconSize(QSize(100, 100))
        self.waypoint_list.itemClicked.connect(self.item_clicked_callback)
        self.waypoint_list.setDragDropMode(QAbstractItemView.InternalMove)
        self.waypoint_list.model().rowsMoved.connect(self.rows_moved_callback)
        #self.waypoint_list.setSelectionMode(QAbstractItemView.MultiSelection)
        #self.waypoint_list.itemDoubleClicked.connect(self.deselect)
        #self.waypoint_list.currentItemChanged.connect(self.currentItemChanged)        
        # layout
        waypoint_selector_layout = QGridLayout()
        waypoint_selector_layout.addWidget(clear_button,        0, 0, 1, 1)
        waypoint_selector_layout.addWidget(delete_button,       0, 1, 1, 1)
        waypoint_selector_layout.addWidget(self.goal_line_edit, 1, 0, 1, 1)
        waypoint_selector_layout.addWidget(rename_button,       1, 1, 1, 1)  
        waypoint_selector_layout.addWidget(self.waypoint_list,    2, 0, 1, 2)
        waypoint_selector_group.setLayout(waypoint_selector_layout)

        # widget layout
        layout = QVBoxLayout()
        layout.addWidget(goal_settings_group)
        layout.addWidget(waypoint_selector_group)
        self.setLayout(layout)

        self.widget_initialized = True


    ### ROS Callbacks

    def set_nav_goals_callback(self, msg: NavGoals):

        self.set_waypoints(msg, append=False)
        self.set_current_waypoint(msg.current_waypoint_index)


    ### GUI Callbacks

    def rows_moved_callback(self, sourceParent, sourceStart, sourceEnd, destinationParent, destinationRow):
        """
        Rows moved due to drag-and-drop
        Note: a drag-and-drop action does not invoke the item clicked callback
        """

        # Modify widget indexing in the display names
        start = min(sourceStart, destinationRow)
        end = max(sourceStart, destinationRow)
        if destinationRow < sourceStart: end += 1
        self.reindex_waypoint_display_names(start, end)

        # update current goal index
        selected_index = self.get_selected_waypoint_index()
        self.current_waypoint_index = selected_index

        # publish the goal change
        self.publish_goals()


    def item_clicked_callback(self, item: QListWidgetItem):
        """
        This returns the waypoint item that was clicked.
        The GUI automatically selects the clicked item prior to this callback.
        The GUI does not automatically deselect the clicked item if it was already selected.
        """

        selected_index = int(self.get_selected_waypoint_index())
        
        # item deselect
        # if current goal index matches the selected index then that means the 
        # selected index was clicked a second time so deselect it
        if selected_index >= 0 and self.current_waypoint_index == selected_index:
            item.setSelected(False)
            self.current_waypoint_index = -1
        # item select
        # just update current goal index; clicked item is already selected by GUI
        else:
            self.current_waypoint_index = selected_index

        # publish the goal change
        self.publish_goals()


    def clear_all_clicked_callback(self):
        
        self.clear_waypoints()

        # publish the goal change
        self.publish_goals()


    def clear_selected_clicked_callback(self):
        """
        Delete selected goal(s)
        """

        # delete selected items
        for item in self.waypoint_list.selectedItems():
            item_index = self.waypoint_list.indexFromItem(item).row()
            self.waypoint_list.takeItem(item_index)
        # set no current goal, since nothing is now selected
        self.current_waypoint_index = -1

        # reindex widget names
        self.reindex_waypoint_display_names()
        
        # publish the goal change
        self.publish_goals()


    def rename_clicked_callback(self):
        """
        Change the display name on the GUI
        (but do not change the stored name since the stored name is also
        referenced externally by core)
        """

        # update selected item names in widget list
        for item in self.waypoint_list.selectedItems():
            item.setText(item.text().split(": ",1)[0] + ": " + self.goal_line_edit.text())


    def set_goal_coord_callback(self):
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

    def publish_goals(self):

        if self.goal_type_combo.currentText() == 'Waypoint':
        
        elif self.goal_type_combo.currentText() == 'Landmark':
            

        self.goal_type_options = [            
            'Waypoint',
            'Landmark',
            'Coordinate',
            'None'
        ]        
        goal_type_label = QLabel("Goal Type")
        self.goal_type_combo = QComboBox()

        msg = NavGoals()
        for i in range(0,self.waypoint_list.count()):
            msg.goal_positions.append(self.waypoint_list.item(i).goalPos)
            msg.goal_names.append(self.waypoint_list.item(i).goalId)
        msg.current_waypoint_index = self.get_selected_waypoint_index()

        self.pub_nav_goals.publish(msg)


    def clear_waypoints(self):
        
        # clear current set of goals
        self.waypoint_list.clear()
        # clear current goal index
        self.current_waypoint_index = -1


    def set_waypoints(self, msg: NavGoals, append=False):
        """
        Set the list of goals
        
        Parameters:
            append  False: overwrite current list of goals
                    True: append to current list of goals
        """
        if not append:
            # clear current set of goals
            self.clear_waypoints()

        for goalId, goalPos in zip(msg.goal_names, msg.goal_positions):
            self.add_waypoint(goalId, goalPos)


    def set_current_waypoint(self, new_goal_index): # msg: NavGoals):
        """
        Set the current goal index and make it the selected item in the list;
        an index value of -1 means no goal is selected
        """
        
        # validate goal index
        if new_goal_index + 1 > self.waypoint_list.count():
            rospy.logerr(f"No goal exists at list index {new_goal_index}")
            return False

        # deselect old current goal
        for item in self.waypoint_list.selectedItems():
            item.setSelected(False)
        # select and set new current goal
        if new_goal_index >= 0:
            self.waypoint_list.item(new_goal_index).setSelected(True)
        self.current_waypoint_index = new_goal_index


    def get_selected_waypoint_index(self):
        """
        Return the index to the first selected item or -1 if no item is selected
        """
        selected_indexes = self.waypoint_list.selectedIndexes()
        if selected_indexes:
            # return first selected index
            return selected_indexes[0].row()
        else:
            return -1


    def add_waypoint(self, waypointId, goalPos):
        """
        Append waypoint to the end of the waypoint list
        """
        # # Get current row
        # row = self.waypoint_list.currentRow()

        # Create widget icon
        icon_path = None
        icon_dir = os.path.join(self.get_gui_src_dir(), 'icons')
        # aruco tags
        if waypointId.startswith('aruco_'):
            str_parts = waypointId.split('_')
            id = int(str_parts[1])
            icon_path = os.path.join(icon_dir, f'aruco-{str(id)}.jpg')
        # waypoint tags
        if waypointId.startswith('waypoint_'):
            icon_path = os.path.join(icon_dir, 'flag.png')
        if icon_path:
            with open(icon_path, 'rb') as f:
                img = f.read()
            qimg = QImage()
            qimg.loadFromData(img)
            qpix = QPixmap.fromImage(qimg)
            qpix = qpix.scaled(75, 75, Qt.KeepAspectRatio)
            qicon = QIcon(qpix)
            item = QListWidgetItem(qicon, str(self.waypoint_list.count()+1) + ": " + waypointId)
        else:
            item = QListWidgetItem(str(self.waypoint_list.count()+1) + ": " + waypointId)

        # Add new item to end of widget list
        item.waypointId = waypointId
        item.goalPos = goalPos
        self.waypoint_list.addItem(item)


    def reindex_waypoint_display_names(self, startIndex=None, endIndex=None):
        """
        Rename widget indexes in the display names
        """

        # Modify widget indexing in the display names
        if self.waypoint_list.count() > 0:
            
            if not startIndex:
                startIndex = 0
            if not endIndex:
                endIndex = self.waypoint_list.count()
            
            # update display name indexes to count from 0 to num_items - 1
            for i in range(startIndex, endIndex):
                item = self.waypoint_list.item(i)
                item.setText(str(i+1) + ": " + item.text().split(": ",1)[1])    


    ### Widget Base Methods

    def set_state(self, settings):
        
        state_change = WidgetBase.set_state(self, settings)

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

        return state_change


    def get_state(self, settings):

        settings = WidgetBase.get_state(self, settings)
        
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

        return settings


    #---------------------
    # Qt Slots
    #
    #  NOTE: the decorator @pyqtSlot() is optional, but is required in some cases
    #        and has the advantage of reducing the amount of memory used and is slightly faster
    #
    #---------------------

    @pyqtSlot()
    def gui_state_changed(self):
        if self.widget_initialized:
            self.state_changed()