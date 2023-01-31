# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import os
import rospy
from std_msgs.msg import Int32

# custom modules
from rtabmap_ros.srv import *
from rtabmap_ros.msg import Landmark, Landmarks
from widget_base import WidgetBase

from core.msg import NavGoals



################################################################################
# Group for frame sequence window
################################################################################
class GoalSelector(WidgetBase, QGroupBox):

    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Goal Control")

        self.build_widget()

        self.current_goal_index = None

        # ROS publishers 
        self.pub_nav_goals = rospy.Publisher("/core_gui/set_nav_goals", NavGoals, queue_size=1)

        # ROS subscribers
        rospy.Subscriber("/core/nav_goals", NavGoals, self.nav_goals_callback)


    def build_widget(self):

        # initialized variable prevents sending GUI state changes for value initialization
        # while building GUI
        self.widget_initialized = False

        # Goal Settings Group
        goal_settings_group = QGroupBox("Goal Settings")
        # visible
        self.visible_checkbox = QCheckBox("Visible")
        self.visible_checkbox.clicked.connect(self.gui_state_changed)
        self.visible_checkbox.setChecked(True)
        # shape
        self.goal_shapes = [            
            'Point',
            'Pillar'
        ]        
        shape_label = QLabel("Shape")
        self.goal_shape_combo = QComboBox()
        self.goal_shape_combo.insertItems(0, self.goal_shapes)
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
        # size
        size_label = QLabel("Size")
        self.goal_size_spinbox = QSpinBox()
        self.goal_size_spinbox.setKeyboardTracking(False)
        self.goal_size_spinbox.valueChanged.connect(self.gui_state_changed)
        self.goal_size_spinbox.setMaximum(3.)
        self.goal_size_spinbox.setMinimum(1.)
        self.goal_size_spinbox.setSingleStep(1.)
        self.goal_size_spinbox.setValue(1.)         
        # layout
        goal_settings_layout = QGridLayout()
        goal_settings_layout.addWidget(self.visible_checkbox,   0, 0, 1, 2)
        goal_settings_layout.addWidget(shape_label,             0, 2, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_shape_combo,   0, 3, 1, 1)
        goal_settings_layout.addWidget(self.blink_checkbox,     1, 0, 1, 2)
        goal_settings_layout.addWidget(blink_rate_label,        1, 2, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.blink_rate_dspinbox,1, 3, 1, 1)
        goal_settings_layout.addWidget(size_label,              2, 0, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_size_spinbox,  2, 1, 1, 1)
        goal_settings_layout.addWidget(scaling_label,           2, 2, 1, 1, Qt.AlignRight)
        goal_settings_layout.addWidget(self.goal_scaling_combo, 2, 3, 1, 1)
        goal_settings_group.setLayout(goal_settings_layout)

        # Goal Selector Group
        goal_selector_group = QGroupBox("Goal Selector")
        # delete goal button
        delete_button = QPushButton("Delete Goal")
        delete_button.clicked.connect(self.delete_goal_clicked_callback)        
        # rename widget
        self.goal_line_edit = QLineEdit("")
        rename_button = QPushButton("Rename")
        rename_button.clicked.connect(self.rename_clicked_callback)
        # selector widget
        self.widget_list = QListWidget()
        self.widget_list.setIconSize(QSize(100, 100))
        self.widget_list.itemClicked.connect(self.item_clicked_callback)
        self.widget_list.setDragDropMode(QAbstractItemView.InternalMove)
        self.widget_list.model().rowsMoved.connect(self.rows_moved_callback)
        #self.widget_list.setSelectionMode(QAbstractItemView.MultiSelection)
        #self.widget_list.itemDoubleClicked.connect(self.deselect)
        #self.widget_list.currentItemChanged.connect(self.currentItemChanged)        
        # layout
        goal_selector_layout = QGridLayout()
        goal_selector_layout.addWidget(delete_button,       0, 0, 1, 2)
        goal_selector_layout.addWidget(self.goal_line_edit, 1, 0, 1, 1)
        goal_selector_layout.addWidget(rename_button,       1, 1, 1, 1)  
        goal_selector_layout.addWidget(self.widget_list,    2, 0, 1, 2)
        goal_selector_group.setLayout(goal_selector_layout)

        # widget layout
        layout = QVBoxLayout()
        layout.addWidget(goal_settings_group)
        layout.addWidget(goal_selector_group)
        self.setLayout(layout)

        self.widget_initialized = True


    ### ROS Callbacks

    def nav_goals_callback(self, msg: NavGoals):
        for goal_position in msg.goal_positions:
            print(goal_position)


    ### GUI Callbacks
    
    def rows_moved_callback(self, sourceParent, sourceStart, sourceEnd, destinationParent, destinationRow):
        """
        Rows moved due to drag-and-drop
        A drag-and-drop action does not also invoke the item clicked callback
        """

        # Modify widget indexing
        start = min(sourceStart, destinationRow)
        end = max(sourceStart, destinationRow)
        if destinationRow < sourceStart: end += 1
        for i in range(start, end):
            item = self.widget_list.item(i)
            item.setText(str(i+1) + ": " + item.text().split(": ",1)[1])

        self.update_current_goal()

        print(f'rows_moved_callback:  current goal {self.current_goal_index}, selected index {self.get_selected_index()}')


    def item_clicked_callback(self, item: QListWidgetItem):
        """
        This returns the item that was clicked.
        The GUI automatically selects the clicked item prior to this callback.
        The GUI does not automatically deselect the clicked item if it was already selected.
        """
        
        selected_index = self.get_selected_index()
        
        # deselect item
        # if current goal index matches the selected index then that means the 
        # selected index was clicked a second time so deselect it
        if selected_index and self.current_goal_index == selected_index:
            item.setSelected(False)

        self.update_current_goal()

        print(f'item_clicked_callback:  current goal {self.current_goal_index}, selected index {self.get_selected_index()}')


    def rename_clicked_callback(self):
        """
        Rename selected goal(s)
        """

        # get selected items
        items = self.widget_list.selectedItems()
        # update item names in widget list
        for item in items:
            item.setText(item.text().split(": ",1)[0] + ": " + self.goal_line_edit.text())


    def delete_goal_clicked_callback(self):
        """
        Delete selected goal(s)
        """

        # get selected items
        items = self.widget_list.selectedItems()
        # delete selected items
        for item in items:
            item_index = self.widget_list.indexFromItem(item)
            self.widget_list.takeItem(item_index)
            
        self.publish_goals()


    ### Other Methods

    def clear_goals(self):
        """
        Clear all goals in the list
        """
        self.widget_list.clear()


    def publish_goals(self):

        msg = NavGoals()
        for item in self.widget_list.items():
            msg.goal_positions.append(item.goalPos)
            msg.goal_ids.append(item.goalName)
        msg.current_goal_index = self.get_selected_index()

        self.pub_nav_goals(msg)


    def set_goals(self, msg, append=False): # msg: NavGoals):
        """
        Set the list of goals
        
        Parameters:
            append  False: overwrite current list of goals
                    True: append to current list of goals
        """
        if not append:
            self.clear_goals()

        for goalId, goalPos in zip(msg.goal_ids, msg.goal_positions):
            self.add_goal(goalId, goalPos)


    def set_current_goal(self, new_goal_index): # msg: NavGoals):
        """
        Set the current goal in the list
        """
        if new_goal_index + 1 > self.widget_list.count():
            rospy.logerr(f"No goal exists at list index {new_goal_index}")
            return False

        if self.current_goal_index != new_goal_index:
            # clear current goal selection
            for item in self.widget_list.selectedItems:
                item.setSelected(False)
            # select desired goal
            self.widget_list.item(new_goal_index)
            # update current goal to match the selection
            self.update_current_goal()


    def get_selected_index(self):
        """
        Return the widget list index to the first selected item or None if no item is selected
        """
        for i in range(0,self.widget_list.count()):
            if self.widget_list.item(i).isSelected():
                return i
        return None


    def update_current_goal(self):
        """
        set the current goal to match the selected item in the GUI
        """
        selected_index = self.get_selected_index()
        
        if self.current_goal_index != selected_index:
            # update current goal
            self.current_goal_index = selected_index
            # publish the update
            if self.current_goal_index is None:
                self.pub_current_goal.publish(Int32(-1))
            else:
                self.pub_current_goal.publish(Int32(self.current_goal_index))


    def add_goal(self, goalName, goalPos):
        """
        Append goal to the end of the goal list
        """
        # # Get current row
        # row = self.widget_list.currentRow()

        # Create icon
        icon_path = None
        icon_dir = os.path.join(self.get_gui_src_dir(), 'icons')
        # aruco tags
        if goalName.startswith('aruco_'):
            str_parts = goalName.split('_')
            id = int(str_parts[1])
            icon_path = os.path.join(icon_dir, f'aruco-{str(id)}.jpg')
        # waypoint tags
        if goalName.startswith('waypoint_'):
            icon_path = os.path.join(icon_dir, 'flag.png')
        if icon_path:
            # aruco_dir = os.path.join(self.get_gui_src_dir(), 'aruco_tags')
            # aruco_file = f'aruco-{str(id)}.jpg'
            with open(icon_path, 'rb') as f:
                img = f.read()
            qimg = QImage()
            qimg.loadFromData(img)
            qpix = QPixmap.fromImage(qimg)
            qpix = qpix.scaled(75, 75, Qt.KeepAspectRatio)
            qicon = QIcon(qpix)
            item = QListWidgetItem(qicon, str(self.widget_list.count()+1) + ": " + goalName)
            #item = QListWidgetItem(qicon, str(row+2) + ": " + goalName)
        else:
            item = QListWidgetItem(str(self.widget_list.count()+1) + ": " + goalName)
            #item = QListWidgetItem(str(row+2) + ": " + goalName)

        # Add new item to end of widget list
        item.goalName = goalName
        item.goalPos = goalPos
        self.widget_list.addItem(item)
        #self.widget_list.insertItem(row+1, item)

        # # Renumber widget list
        # for i in range(row+2, self.widget_list.count()):
        #     item = self.widget_list.item(i)
        #     item.setText(str(i+1) + ": " + item.text().split(": ",1)[1])


    ### Widget Base Methods

    def set_state(self, settings):
        
        state_change = WidgetBase.set_state(self, settings)

        if settings.goal_shape == 'point' and self.goal_shape_combo.getCurrentIndex() != 0:
            self.goal_shape_combo.setCurrentIndex(0)
            state_change = True
        elif settings.goal_shape == 'pillar' and self.goal_shape_combo.getCurrentIndex() != 1:
            self.goal_shape_combo.setCurrentIndex(1)
            state_change = True

        if settings.goal_scaling == 'fixed' and self.goal_scaling_combo.getCurrentIndex() != 0:
            self.goal_scaling_combo.setCurrentIndex(0)
            state_change = True
        elif settings.goal_scaling == 'dynamic' and self.goal_scaling_combo.getCurrentIndex() != 1:
            self.goal_scaling_combo.setCurrentIndex(1)
            state_change = True

        return state_change


    def get_state(self, settings):

        settings = WidgetBase.get_state(self, settings)

        if self.goal_shape_combo.currentIndex() == 0:
            settings.goal_shape = 'point'
        elif self.goal_shape_combo.currentIndex() == 1:
            settings.goal_shape = 'pillar'
        if self.goal_scaling_combo.currentIndex() == 0:
            settings.goal_scaling = 'fixed'
        elif self.goal_scaling_combo.currentIndex() == 1:
            settings.goal_scaling = 'dynamic'
        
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