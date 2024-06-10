# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import os
import rospy
import traceback

# ROS
from std_msgs.msg import String, Empty
from geometry_msgs.msg import Point

# custom modules
from rtabmap_ros.srv import *
from rviz_plugin_waypoint_selector.msg import Waypoint, Waypoints
from widget_base import WidgetBase
from core.srv import GUISettingsRequest, GUISettingsResponse


################################################################################
# Group for frame sequence window
################################################################################
class WaypointSelector(WidgetBase, QGroupBox):

    # Qt signals must be defined as class variables
    set_waypoints_signal = pyqtSignal(Waypoints)
    set_current_waypoint_signal = pyqtSignal(int)

    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Waypoint Selector")

        # Connect Qt Signals
        self.set_waypoints_signal.connect(self.set_waypoints_slot)
        self.set_current_waypoint_signal.connect(self.set_current_waypoint_slot)

        self.build_widget()

        self.current_waypoint_index = None

        # ROS publishers 
        self.pub_waypoints = rospy.Publisher("/core_gui/set_waypoints", Waypoints, queue_size=1)
        self.pub_load_waypoints_from_file = rospy.Publisher("/core_gui/load_waypoints_from_file", String, queue_size=1)
        self.pub_save_waypoints_to_file = rospy.Publisher("/core_gui/save_waypoints_to_file", String, queue_size=1)

        # ROS subscribers
        rospy.Subscriber("/core/set_waypoints", Waypoints, self.set_waypoints_callback)


    def build_widget(self):

        # initialized variable prevents sending GUI state changes for value initialization
        # while building GUI
        self.widget_initialized = False

        # reference variables
        self.default_waypoint_load_dir = "/"

        # Waypoint Selector Group
        #waypoint_selector_group = QGroupBox("Waypoint Selector")
        # waypoints load from file
        self.load_waypoints_from_file_button = QPushButton("Load Waypoints from File")
        self.load_waypoints_from_file_button.clicked.connect(self.load_waypoints_from_file_button_clicked_callback)
        #self.load_waypoints_from_file_editor = QLineEdit("")
        #self.load_waypoints_from_file_editor.setEnabled(False)
        # waypoints save to file
        self.save_waypoints_to_file_button = QPushButton("Save Waypoints to File")
        self.save_waypoints_to_file_button.clicked.connect(self.save_waypoints_to_file_button_clicked_callback)
        # clear all button
        clear_all_button = QPushButton("Clear All")
        clear_all_button.clicked.connect(self.clear_all_clicked_callback)     
        # clear selected button
        clear_selected_button = QPushButton("Clear Selected")
        clear_selected_button.clicked.connect(self.clear_selected_clicked_callback)        
        # rename widget
        self.waypoint_line_edit = QLineEdit("")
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
        waypoint_selector_layout.addWidget(self.load_waypoints_from_file_button, 0, 0, 1, 1)
        waypoint_selector_layout.addWidget(self.save_waypoints_to_file_button, 0, 1, 1, 1)
        waypoint_selector_layout.addWidget(clear_all_button,        2, 0, 1, 1)
        waypoint_selector_layout.addWidget(clear_selected_button,   2, 1, 1, 1)
        waypoint_selector_layout.addWidget(self.waypoint_line_edit, 3, 0, 1, 1)
        waypoint_selector_layout.addWidget(rename_button,           3, 1, 1, 1)  
        waypoint_selector_layout.addWidget(self.waypoint_list,      4, 0, 1, 2)
        #waypoint_selector_group.setLayout(waypoint_selector_layout)
        self.setLayout(waypoint_selector_layout)

        self.widget_initialized = True


    #---------------------
    # Qt Slots
    #
    #  NOTE: The decorator @pyqtSlot() is optional, but is required in some cases
    #        and has the advantage of reducing the amount of memory used and is slightly faster.
    #
    #---------------------

    @pyqtSlot()
    def gui_state_changed(self):

        rospy.logdebug("WaypointSelector::gui_state_changed()")

        if self.widget_initialized:
            self.state_changed()

        rospy.logdebug(" return WaypointSelector::gui_state_changed()")

    @pyqtSlot(Waypoints)
    def set_waypoints_slot(self, msg: Waypoints):
        """
        Set the list of waypoints
        
        Parameters:
            append  False: overwrite current list of waypoints
                    True: append to current list of waypoints
        """
        rospy.logdebug("WaypointSelector::set_waypoints_slot()")

        # if not append:
        #     # clear current set of waypoints
        #     self.clear_waypoints()
        self.clear_waypoints()

        for waypoint in msg.waypoints:
            self.add_waypoint(waypoint.name, waypoint.position)

        rospy.logdebug(" return WaypointSelector::set_waypoints_slot()")

    @pyqtSlot(int)
    def set_current_waypoint_slot(self, new_waypoint_index: int):
        """
        Set the current waypoint index and make it the selected item in the list;
        an index value of -1 means no waypoint is selected
        """
        
        rospy.logdebug("WaypointSelector::set_current_waypoint_slot()")

        # validate waypoint index
        if new_waypoint_index + 1 > self.waypoint_list.count():
            rospy.logerr(f"No waypoint exists at list index {new_waypoint_index}")
            return False

        # deselect old current waypoint
        for item in self.waypoint_list.selectedItems():
            item.setSelected(False)
        # select and set new current waypoint
        if new_waypoint_index >= 0:
            self.waypoint_list.item(new_waypoint_index).setSelected(True)
        self.current_waypoint_index = new_waypoint_index

        rospy.logdebug(" return WaypointSelector::set_current_waypoint_slot()")

    @pyqtSlot()
    def rows_moved_callback(self, sourceParent, sourceStart, sourceEnd, destinationParent, destinationRow):
        """
        Rows moved due to drag-and-drop
        Note: a drag-and-drop action does not invoke the item clicked callback
        """

        rospy.logdebug("WaypointSelector::rows_moved_callback()")

        # Modify widget indexing in the display names
        start = min(sourceStart, destinationRow)
        end = max(sourceStart, destinationRow)
        if destinationRow < sourceStart: end += 1
        self.reindex_waypoint_display_names(start, end)

        # update current waypoint index
        selected_index = self.get_selected_waypoint_index()
        self.current_waypoint_index = selected_index

        # publish the waypoint change
        self.publish_waypoints()

        rospy.logdebug("exit WaypointSelector::rows_moved_callback()")

    @pyqtSlot(QListWidgetItem)
    def item_clicked_callback(self, item: QListWidgetItem):
        """
        This returns the waypoint item that was clicked.
        The GUI automatically selects the clicked item prior to this callback.
        The GUI does not automatically deselect the clicked item if it was already selected.
        """

        rospy.logdebug("WaypointSelector::item_clicked_callback()")

        selected_index = int(self.get_selected_waypoint_index())
        
        # item deselect
        # if current waypoint index matches the selected index then that means the 
        # selected index was clicked a second time so deselect it
        if selected_index >= 0 and self.current_waypoint_index == selected_index:
            item.setSelected(False)
            self.current_waypoint_index = -1
        # item select
        # just update current waypoint index; clicked item is already selected by GUI
        else:
            self.current_waypoint_index = selected_index

        # publish the waypoint change
        self.publish_waypoints()

        rospy.logdebug("exit WaypointSelector::item_clicked_callback()")

    @pyqtSlot()
    def clear_all_clicked_callback(self):

        rospy.logdebug("WaypointSelector::clear_all_clicked_callback()")
        
        self.clear_waypoints()

        # publish the waypoint change
        self.publish_waypoints()

        rospy.logdebug("exit WaypointSelector::clear_all_clicked_callback()")

    @pyqtSlot()
    def clear_selected_clicked_callback(self):
        """
        Delete selected waypoint(s)
        """

        rospy.logdebug("WaypointSelector::clear_selected_clicked_callback()")

        # delete selected items
        for item in self.waypoint_list.selectedItems():
            item_index = self.waypoint_list.indexFromItem(item).row()
            self.waypoint_list.takeItem(item_index)
        # set no current waypoint, since nothing is now selected
        self.current_waypoint_index = -1

        # reindex widget names
        self.reindex_waypoint_display_names()
        
        # publish the waypoint change
        self.publish_waypoints()

        rospy.logdebug("exit WaypointSelector::clear_selected_clicked_callback()")

    @pyqtSlot()
    def rename_clicked_callback(self):
        """
        Change the display name on the GUI
        (but do not change the stored name since the stored name is also
        referenced externally by core)
        """

        rospy.logdebug("WaypointSelector::rename_clicked_callback()")

        # update selected item names in widget list
        for item in self.waypoint_list.selectedItems():
            item.setText(item.text().split(": ",1)[0] + ": " + self.waypoint_line_edit.text())

        rospy.logdebug(" return WaypointSelector::rename_clicked_callback()")

    @pyqtSlot()
    def load_waypoints_from_file_button_clicked_callback(self):
        
        # display file dialog for user to select the config file
        waypoint_file, _ = QFileDialog.getOpenFileName(self, "Load Waypoints from File", self.default_waypoint_load_dir)
        if waypoint_file == '':
            # return if user canceled selection
            return

        # update default load/save directory with user's selection
        self.default_waypoint_load_dir = os.path.dirname(waypoint_file)

        # # store user's selection
        # self.load_waypoints_from_file_editor.setText(waypoint_file)
        
        # publish load waypoints message
        msg = String()
        msg.data = waypoint_file
        self.pub_load_waypoints_from_file.publish(msg)


    @pyqtSlot()
    def save_waypoints_to_file_button_clicked_callback(self):

        # display file dialog for user to select the config file
        waypoint_file, _ = QFileDialog.getSaveFileName(self, "Save Waypoints to File", self.default_waypoint_load_dir)
        if waypoint_file == '':
            # return if user canceled selection
            return

        # update default load/save directory with user's selection
        self.default_waypoint_load_dir = os.path.dirname(waypoint_file)

        # publish save waypoints message
        msg = String()
        msg.data = waypoint_file
        self.pub_save_waypoints_to_file.publish(msg)



    ### ROS Callbacks

    def set_waypoints_callback(self, msg: Waypoints):

        rospy.logdebug("WaypointSelector::set_waypoints_callback()")

        self.set_waypoints_signal.emit(msg)
        self.set_current_waypoint_signal.emit(msg.current_waypoint_index)

        rospy.logdebug(" return WaypointSelector::set_waypoints_callback()")


    ### Other Methods

    def publish_waypoints(self):

        rospy.logdebug("WaypointSelector::publish_waypoints()")

        msg = Waypoints()
        for i in range(0,self.waypoint_list.count()):
            wpt = Waypoint()
            wpt.position = self.waypoint_list.item(i).waypointPos
            wpt.name = self.waypoint_list.item(i).waypointName
            msg.waypoints.append(wpt)
        msg.current_waypoint_index = self.get_selected_waypoint_index()

        self.pub_waypoints.publish(msg)

        rospy.logdebug(" return WaypointSelector::publish_waypoints()")


    def clear_waypoints(self):
        
        rospy.logdebug("WaypointSelector::clear_waypoints()")
        
        # clear current set of waypoints
        self.waypoint_list.clear()
        # clear current waypoint index
        self.current_waypoint_index = -1

        rospy.logdebug(" return WaypointSelector::clear_waypoints()")


    def get_selected_waypoint_index(self):
        """
        Return the index to the first selected item or -1 if no item is selected
        """
        
        rospy.logdebug("WaypointSelector::get_selected_waypoint_index() [NO RETURN PRINT]")
        
        selected_indexes = self.waypoint_list.selectedIndexes()
        if selected_indexes:
            # return first selected index
            return selected_indexes[0].row()
        else:
            return -1


    def add_waypoint(self, waypointName, waypointPos):
        """
        Append waypoint to the end of the waypoint list
        """
        rospy.logdebug("WaypointSelector::add_waypoint()")

        # Create widget icon
        icon_path = None
        icon_dir = os.path.join(self.get_gui_src_dir(), 'icons')
        # aruco tags
        if waypointName.startswith('aruco_'):
            str_parts = waypointName.split('_')
            id = int(str_parts[1])
            icon_path = os.path.join(icon_dir, f'aruco-{str(id)}.jpg')
        # waypoint tags
        if waypointName.startswith('waypoint_'):
            icon_path = os.path.join(icon_dir, 'flag.png')
        if icon_path:
            with open(icon_path, 'rb') as f:
                img = f.read()
            qimg = QImage()
            qimg.loadFromData(img)
            qpix = QPixmap.fromImage(qimg)
            qpix = qpix.scaled(75, 75, Qt.KeepAspectRatio)
            qicon = QIcon(qpix)
            item = QListWidgetItem(qicon, str(self.waypoint_list.count()+1) + ": " + waypointName)
        else:
            item = QListWidgetItem(str(self.waypoint_list.count()+1) + ": " + waypointName)

        # Add new item to end of widget list
        item.waypointName = waypointName
        item.waypointPos = waypointPos
        self.waypoint_list.addItem(item)

        rospy.logdebug(" return WaypointSelector::add_waypoint()")


    def reindex_waypoint_display_names(self, startIndex=None, endIndex=None):
        """
        Rename widget indexes in the display names
        """

        rospy.logdebug("WaypointSelector::reindex_waypoint_display_names()")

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

        rospy.logdebug(" return WaypointSelector::reindex_waypoint_display_names()")


    ### Widget Base Methods

    def set_state(self, settings: GUISettingsResponse):
        
        rospy.logdebug("WaypointSelector::set_state()")

        state_change = WidgetBase.set_state(self, settings)

        # waypoint load from file default directory
        if settings.default_waypoint_load_dir != self.default_waypoint_load_dir:
            self.default_waypoint_load_dir = settings.default_waypoint_load_dir
            state_change = True

        rospy.logdebug(" return WaypointSelector::set_state()")
        return state_change


    def get_state(self, settings: GUISettingsRequest):

        rospy.logdebug("WaypointSelector::get_state()")

        settings = WidgetBase.get_state(self, settings)

        rospy.logdebug(" return WaypointSelector::get_state()")
        return settings
