# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import os
import traceback
import rospy
from std_msgs.msg import Int32, Empty, String

# custom modules
from rtabmap_ros.srv import *
from rtabmap_ros.msg import Landmark, Landmarks
from widget_base import WidgetBase
from core.srv import GUISettingsRequest, GUISettingsResponse


################################################################################
# Group for frame sequence window
################################################################################
class LandmarkControl(WidgetBase, QGroupBox):

    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Landmark Control")

        # Access to entire gui
        self.experiment_tab = parent
        
        # Color table for list icons
        self.COLORTABLE=[]
        for i in range(256): self.COLORTABLE.append(qRgb(i,i,i))

        self.selected_landmark_id = None
        self.landmarks = {}

        # create GUI widget
        self.build_widget()

        # ROS publishers 
        self.pub_selected_landmark = rospy.Publisher("/core_gui/set_selected_landmark_id", Int32, queue_size=1)
        self.pub_add_to_waypoints = rospy.Publisher("/core_gui/add_landmarks_to_waypoints", Int32, queue_size=1)
        self.pub_load_landmarks_from_file = rospy.Publisher("/core_gui/load_landmarks_from_file", String, queue_size=1)
        self.pub_remove_all_landmarks_from_map = rospy.Publisher("/core_gui/remove_all_landmarks", Empty, queue_size=1)
        self.pub_set_landmarks_size = rospy.Publisher("/core_gui/set_landmarks_size", Landmarks, queue_size=1)

        # ROS subscribers
        rospy.Subscriber('/core/set_landmarks', Landmarks, self.set_landmarks, queue_size=1)


    def build_widget(self):

        # initialized variable prevents sending GUI state changes for value initialization
        # while building GUI
        self.widget_initialized = False

        # reference variables
        self.default_landmark_load_dir = "/"

        # Landmark Settings Group
        landmark_settings_group = QGroupBox()
        # visibility
        self.landmark_visibility_options = [            
            'None',
            'Selected',
            'All'
        ]
        visible_label = QLabel("Visibility")
        self.landmark_visibility_combo = QComboBox()
        self.landmark_visibility_combo.insertItems(0, self.landmark_visibility_options)
        self.landmark_visibility_combo.currentIndexChanged.connect(self.gui_state_changed)
        self.landmark_visibility_combo.setCurrentIndex(0)
        self.landmark_visibility_combo.setMaximumWidth(70)
        # occlusion control
        self.show_occluded_landmarks_checkbox = QCheckBox("Show Occluded")
        self.show_occluded_landmarks_checkbox.clicked.connect(self.gui_state_changed)
        self.show_occluded_landmarks_checkbox.setChecked(False)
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
        self.limit_landmark_depth_checkbox = QCheckBox("Depth Limited")
        self.limit_landmark_depth_checkbox.clicked.connect(self.limit_landmark_depth_checkbox_changed)
        self.limit_landmark_depth_checkbox.setChecked(True)
        # max depth
        max_depth_label = QLabel("Max Depth (ft)")
        self.landmark_max_depth_dspinbox = QDoubleSpinBox()
        self.landmark_max_depth_dspinbox.setKeyboardTracking(False)
        self.landmark_max_depth_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.landmark_max_depth_dspinbox.setRange(0, 200)
        self.landmark_max_depth_dspinbox.setSingleStep(1)
        self.landmark_max_depth_dspinbox.setValue(30)
        # shape
        self.landmark_shape_options = [            
            'Point',
            'Pillar'
        ]
        shape_label = QLabel("Shape")
        self.landmark_shape_combo = QComboBox()
        self.landmark_shape_combo.insertItems(0, self.landmark_shape_options)
        self.landmark_shape_combo.currentIndexChanged.connect(self.landmark_shape_combo_changed)
        self.landmark_shape_combo.setCurrentIndex(0)
        self.landmark_shape_combo.setMaximumWidth(75)
        # scaling        
        self.landmark_scaling_options = [
            'Fixed', 
            'Dynamic'
        ]
        scaling_label = QLabel("Scaling")
        self.landmark_scaling_combo = QComboBox()
        self.landmark_scaling_combo.insertItems(0, self.landmark_scaling_options)
        self.landmark_scaling_combo.currentIndexChanged.connect(self.landmark_scaling_combo_changed)
        self.landmark_scaling_combo.setCurrentIndex(0)
        self.landmark_scaling_combo.setMaximumWidth(75) 
        # size
        size_label = QLabel("Size")
        self.landmark_size_dspinbox = QDoubleSpinBox()
        self.landmark_size_dspinbox.setKeyboardTracking(False)
        self.landmark_size_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.landmark_size_dspinbox.setRange(.01, 10)
        self.landmark_size_dspinbox.setSingleStep(1)
        self.landmark_size_dspinbox.setValue(1)
        # clip height
        self.clip_height_checkbox = QCheckBox("Clip Height")
        self.clip_height_checkbox.clicked.connect(self.gui_state_changed)
        self.clip_height_checkbox.setChecked(True)

        # layout
        landmark_settings_layout = QGridLayout()
        landmark_settings_layout.addWidget(visible_label,                      0, 0, 1, 1, Qt.AlignRight)
        landmark_settings_layout.addWidget(self.landmark_visibility_combo,     0, 1, 1, 1)
        landmark_settings_layout.addWidget(self.blink_checkbox,                0, 2, 1, 2, Qt.AlignRight)        
        landmark_settings_layout.addWidget(self.limit_landmark_depth_checkbox, 0, 4, 1, 2, Qt.AlignRight)
        landmark_settings_layout.addWidget(self.show_occluded_landmarks_checkbox, 1, 0, 1, 2, Qt.AlignRight)
        landmark_settings_layout.addWidget(blink_rate_label,              1, 2, 1, 1, Qt.AlignRight)
        landmark_settings_layout.addWidget(self.blink_rate_dspinbox,      1, 3, 1, 1)
        landmark_settings_layout.addWidget(max_depth_label,               1, 4, 1, 1, Qt.AlignRight)
        landmark_settings_layout.addWidget(self.landmark_max_depth_dspinbox, 1, 5, 1, 1)
        landmark_settings_layout.addWidget(shape_label,                   2, 0, 1, 1, Qt.AlignRight)
        landmark_settings_layout.addWidget(self.landmark_shape_combo,     2, 1, 1, 1)
        landmark_settings_layout.addWidget(scaling_label,                 2, 2, 1, 1, Qt.AlignRight)
        landmark_settings_layout.addWidget(self.landmark_scaling_combo,   2, 3, 1, 1)
        landmark_settings_layout.addWidget(size_label,                    2, 4, 1, 1, Qt.AlignRight)
        landmark_settings_layout.addWidget(self.landmark_size_dspinbox,   2, 5, 1, 1)
        landmark_settings_layout.addWidget(self.clip_height_checkbox,     3, 0, 1, 2, Qt.AlignRight)
        landmark_settings_group.setLayout(landmark_settings_layout)


        # Landmark Selector Group
        landmark_selector_group = QGroupBox("Landmark Selector")
        # add nav goal button
        add_to_waypoints_button = QPushButton("Add to Waypoints")
        add_to_waypoints_button.clicked.connect(self.add_to_waypoints_clicked_callback)
        # landmark load from file
        self.load_landmarks_from_file_button = QPushButton("Load Landarks from File")
        self.load_landmarks_from_file_button.clicked.connect(self.load_landmarks_from_file_button_clicked_callback)
        self.load_landmarks_from_file_editor = QLineEdit("")
        self.load_landmarks_from_file_editor.setEnabled(False)
        # clear all button
        clear_all_button = QPushButton("Clear All Landmarks")
        clear_all_button.clicked.connect(self.clear_all_clicked_callback)
        # rename
        self.rename_line_edit = QLineEdit("")
        rename_button = QPushButton("Rename")
        rename_button.clicked.connect(self.rename_clicked_callback)
        # set size
        set_size_button = QPushButton("Set Size")
        set_size_button.clicked.connect(self.set_size_clicked_callback)
        self.selected_size_dspinbox = QDoubleSpinBox()
        self.selected_size_dspinbox.setKeyboardTracking(False)
        self.selected_size_dspinbox.setRange(.01, 10)
        self.selected_size_dspinbox.setSingleStep(0.1)
        self.selected_size_dspinbox.setValue(0.1)

        # selector widget
        self.widget_list = QListWidget()
        self.widget_list.setIconSize(QSize(100, 100))
        self.widget_list.itemClicked.connect(self.item_clicked)
        self.widget_list.setDragDropMode(QAbstractItemView.InternalMove)
        self.widget_list.model().rowsMoved.connect(self.rowsMoved)
        # layout
        landmark_selector_layout = QGridLayout()
        landmark_selector_layout.addWidget(self.load_landmarks_from_file_button, 0, 0, 1, 1)
        landmark_selector_layout.addWidget(self.load_landmarks_from_file_editor, 0, 1, 1, 1)
        landmark_selector_layout.addWidget(clear_all_button,        1, 0, 1, 1)
        landmark_selector_layout.addWidget(add_to_waypoints_button, 1, 1, 1, 1)
        landmark_selector_layout.addWidget(rename_button,           2, 0, 1, 1)
        landmark_selector_layout.addWidget(self.rename_line_edit,   2, 1, 1, 1)
        landmark_selector_layout.addWidget(set_size_button,             3, 0, 1, 1)
        landmark_selector_layout.addWidget(self.selected_size_dspinbox, 3, 1, 1, 1)        
        landmark_selector_layout.addWidget(self.widget_list,        4, 0, 1, 2)
        landmark_selector_group.setLayout(landmark_selector_layout)

        # widget layout
        layout = QVBoxLayout()
        layout.addWidget(landmark_settings_group)
        layout.addWidget(landmark_selector_group)
        self.setLayout(layout)

        # configure linked widgets
        self.process_landmark_scaling_combo_changed()
        self.process_limit_landmark_depth_checkbox_changed()
        self.process_blink_checkbox_changed()
        self.process_landmark_shape_combo_changed()

        self.widget_initialized = True


    #---------------------
    # Qt Slots
    #---------------------

    @pyqtSlot()
    def gui_state_changed(self):
        if self.widget_initialized:
            self.state_changed()

    @pyqtSlot()
    def landmark_scaling_combo_changed(self):
        self.process_landmark_scaling_combo_changed()
        self.gui_state_changed()

    @pyqtSlot()
    def limit_landmark_depth_checkbox_changed(self):
        self.process_limit_landmark_depth_checkbox_changed()
        self.gui_state_changed()

    @pyqtSlot()
    def blink_checkbox_changed(self):
        self.process_blink_checkbox_changed()
        self.gui_state_changed()

    @pyqtSlot()
    def landmark_shape_combo_changed(self):
        self.process_landmark_shape_combo_changed()
        self.gui_state_changed()

    @pyqtSlot()
    def add_to_waypoints_clicked_callback(self):

        if self.selected_landmark_id is None:
            return

        # send selected landmark id
        msg = Int32()
        msg.data = self.selected_landmark_id
        self.pub_add_to_waypoints.publish(msg)

    @pyqtSlot()
    def clear_all_clicked_callback(self):

        # first deselect any selected landmark
        self.set_selected_landmark_id(None)

        # publish request to clear all landmarks
        self.pub_remove_all_landmarks_from_map.publish()

    # Core does not have support for clearing specific landmarks outside RTABMap
    # therefore, we can only request to clear all of landmarks at once from here
    # @pyqtSlot()
    # def clear_selected_clicked_callback(self):
    #     """
    #     Delete selected waypoint(s)
    #     """
    #     # delete selected items
    #     if self.widget_list.selectedItems() is None:
    #         return
    #     for item in self.widget_list.selectedItems():
    #         item_index = self.widget_list.indexFromItem(item).row()
    #         self.widget_list.takeItem(item_index)
    #     self.set_selected_landmark_id(None)
        
    @pyqtSlot()
    def rename_clicked_callback(self):
        """
        Change the display name on the GUI
        (but do not change the stored name since the stored name is also
        referenced externally by core)
        """

        # Get current row and item
        items = self.widget_list.selectedItems()
        # Update name in frame sequence and widget list
        for item in items:
            item.setText(item.text().split(": ",1)[0] + ": " + self.rename_line_edit.text())

    @pyqtSlot()
    def load_landmarks_from_file_button_clicked_callback(self):
        
        # display file dialog for user to select the config file
        landmark_file, _ = QFileDialog.getOpenFileName(self, "Load Landmarks from File", self.default_landmark_load_dir)
        if landmark_file == '':
            # return if user canceled selection
            return

        # update default load directory with user's selection
        self.default_landmark_load_dir = os.path.dirname(landmark_file)

        # store user's selection
        self.load_landmarks_from_file_editor.setText(landmark_file)
        
        # publish load landmarks message
        msg = String()
        msg.data = landmark_file
        self.pub_load_landmarks_from_file.publish(msg)

        # The landmark file editor display is not a state change that needs to be sent to core
        # if self.widget_initialized:
        #     self.state_changed()

    @pyqtSlot()
    def set_size_clicked_callback(self):

        # only update the selected landmark
        if self.selected_landmark_id is None:
            return
        
        # copy the selected landmark and set its size
        landmark = self.landmarks[self.selected_landmark_id]
        landmark.landmarkSize = self.selected_size_dspinbox.value()

        # send message to update landmarks size        
        msg = Landmarks()
        msg.landmarks = [landmark]
        self.pub_set_landmarks_size.publish(msg)


    # List callbacks
    #@pyqtSlot()
    def rowsMoved(self, sourceParent, sourceStart, sourceEnd, destinationParent, destinationRow):
        """
        Rows moved (due to drag and drop)
        """

        # Modify widget indexing
        start = min(sourceStart, destinationRow)
        end = max(sourceStart, destinationRow)
        if destinationRow < sourceStart: end += 1
        for i in range(start, end):
            item = self.widget_list.item(i)
            item.setText(str(i+1) + ": " + item.text().split(": ",1)[1])    

    # Using @pyqtSlot() here breaks for some reason related to argument requirements
    #@pyqtSlot()
    def item_clicked(self, item: QListWidgetItem):

        # TODO: this routine does not properly support or handle multi-selection
        #       this requires the user to only select one landmark at a time and
        #       system behavior is undefined if the user selects multiple landmarks
        
        # select item
        if self.selected_landmark_id is None or self.selected_landmark_id != item.landmarkId:
            self.set_selected_landmark_id(item.landmarkId)
        # deselect item
        else:
            item.setSelected(False)
            self.set_selected_landmark_id(None)


    #
    # NOTE: This callback modifies the GUI directly from the callback thread
    #       rather than using a slot to modify the GUI from the GUI Main thread.
    #       As a result, this could occasionally crash the Qt GUI.
    #       The reason for modifying the GUI directly
    #       from this thread is that using a slot would require defining a 
    #       complicated custom data type to hold the landmark message which
    #       would take some time to implement.
    #
    #@pyqtSlot()
    def set_landmarks(self, msg: Landmarks):
        """
        Set landmarks shown by GUI
        """

        # first delete any landmarks not included in the new set
        new_landmark_ids = [landmark.landmarkId for landmark in msg.landmarks]
        # iterate in reverse order to allow item removal while iterating by index
        for index in range(self.widget_list.count()-1, -1, -1):
            item = self.widget_list.item(index)
            if item.landmarkId not in new_landmark_ids:
                # if landmark is selected, deselect it prior to removal
                if item.landmarkId == self.selected_landmark_id:
                    self.set_selected_landmark_id(None)
                # remove landmark
                self.widget_list.takeItem(index)
                self.landmarks.pop(item.landmarkId, None)

        # add new landmarks to GUI and update current landmark info
        for landmark in msg.landmarks:
            if landmark.landmarkId not in self.landmarks.keys():
                # add landmark to GUI
                self.add_landmark_to_gui(landmark)
            else:
                # update description of current landmarks (in case landmark size changed)
                self.update_landmark_description(landmark)
            # update landmark info
            self.landmarks[landmark.landmarkId] = landmark


    ### Other Methods

    def process_landmark_scaling_combo_changed(self):

        if self.landmark_scaling_options[self.landmark_scaling_combo.currentIndex()] == 'Fixed':
            
            # step by 1 for fixed projected size in pixels
            self.landmark_size_dspinbox.setSingleStep(1)
            
            # round current value to whole number not smaller than 1
            value = max(1, round(self.landmark_size_dspinbox.value()))
            self.landmark_size_dspinbox.setValue(value)

        elif self.landmark_scaling_options[self.landmark_scaling_combo.currentIndex()] == 'Dynamic':
            
            # step by 0.1 for phyisical size in meters
            self.landmark_size_dspinbox.setSingleStep(0.1)

        else:
            rospy.logerr("Invalid goal scaling option")

    def process_limit_landmark_depth_checkbox_changed(self):
        if self.limit_landmark_depth_checkbox.isChecked():
            self.landmark_max_depth_dspinbox.setEnabled(True)
        else:
            self.landmark_max_depth_dspinbox.setEnabled(False)

    def process_blink_checkbox_changed(self):
        if self.blink_checkbox.isChecked():
            self.blink_rate_dspinbox.setEnabled(True)
        else:
            self.blink_rate_dspinbox.setEnabled(False)

    def process_landmark_shape_combo_changed(self):
        if self.landmark_shape_options[self.landmark_shape_combo.currentIndex()] == 'Point':
            self.clip_height_checkbox.setEnabled(False)
        elif self.landmark_shape_options[self.landmark_shape_combo.currentIndex()] == 'Pillar':
            self.clip_height_checkbox.setEnabled(True)
        else:
            rospy.logerr("Invalid landmark shape option")


    def add_landmark_to_gui(self, landmark):
        """
        add new landmark to GUI list
        """

        # Load landmark icon
        icon_dir = os.path.join(self.get_gui_src_dir(), 'icons')
        icon_file = self.get_matching_filename(icon_dir, landmark.description)
        if icon_file is not None:
            # load icon image from file
            with open(os.path.join(icon_dir, icon_file), 'rb') as f:
                img = f.read()
            qimg = QImage()
            qimg.loadFromData(img)
            qpix = QPixmap.fromImage(qimg)
            qpix = qpix.scaled(75, 75, Qt.KeepAspectRatio)
        else:
            # use default icon (blank image)
            qimg = QImage(75, 75, QImage.Format_RGB32)
            color = QColor(*(50, 50, 50))
            qimg.fill(color)
            qpix = QPixmap.fromImage(qimg)
        qicon = QIcon(qpix)

        # Get current row from widget
        row = self.widget_list.currentRow()

        # Add new item to widget list
        item = QListWidgetItem(qicon, str(row+2) + ": " + landmark.description + " (size: " + f"{landmark.landmarkSize}" + ")")
        item.landmarkId = landmark.landmarkId
        item.landmarkName = landmark.description
        item.landmarkSize = landmark.landmarkSize
        self.widget_list.insertItem(row+1, item)

        # Renumber widget list
        for i in range(row+2, self.widget_list.count()):
            item = self.widget_list.item(i)
            item.setText(str(i+1) + ": " + item.text().split(": ",1)[1])


    def update_landmark_description(self, landmark):

        for index in range(0,self.widget_list.count()):
            item = self.widget_list.item(index)
            if item.landmarkId == landmark.landmarkId:
                # update the item description
                item.setText(str(index+1) + ": " + landmark.description + " (size: " + f"{landmark.landmarkSize}" + ")")


    def get_matching_filename(self, directory, filename_without_ext):
        """
        Checks whether the specified filename exists in the given directory
        without considering the file extension

        Returns:
            str or None: Full filename (including extension) if a matching file exists, None otherwise
        """

        files = os.listdir(directory)
        files_without_extensions = [os.path.splitext(file)[0] for file in files]
        if filename_without_ext in files_without_extensions:
            # Find the matching filename with extension
            for file in files:
                if os.path.splitext(file)[0] == filename_without_ext:
                    return file
        else:
            return None


    # def addAruco(self, aruco_name, landmark_id):
    #     """
    #     add frame to sequence  
    #     """

    #     # Get current row
    #     row = self.widget_list.currentRow()

    #     # Create icon from aruco tag
    #     aruco_dir = os.path.join(self.get_gui_src_dir(), 'icons')
    #     aruco_file = f'aruco-{str(landmark_id)}.jpg'
    #     with open(os.path.join(aruco_dir, aruco_file), 'rb') as f:
    #         img = f.read()
    #     qimg = QImage()
    #     qimg.loadFromData(img)
    #     qpix = QPixmap.fromImage(qimg)
    #     qpix = qpix.scaled(75, 75, Qt.KeepAspectRatio)
    #     qicon = QIcon(qpix)

    #     # Add new item to widget list
    #     #item = QListWidgetItem(str(row+2) + ": " + aruco_name)
    #     item = QListWidgetItem(qicon, str(row+2) + ": " + aruco_name)
    #     item.landmarkId = landmark_id
    #     item.landmarkName = aruco_name
    #     self.widget_list.insertItem(row+1, item)

    #     # Set current row to new item
    #     #self.widget_list.setCurrentRow(row+1)

    #     # # Change info text
    #     # self.info.setText("Landmark " + str(row+2) + " of  " + str(self.widget_list.count()))

    #     # Renumber widget list
    #     for i in range(row+2, self.widget_list.count()):
    #         item = self.widget_list.item(i)
    #         item.setText(str(i+1) + ": " + item.text().split(": ",1)[1])


    def clear_gui_landmarks(self):
        
        # clear current set of landmarks
        self.widget_list.clear()
        self.landmarks = {}
        self.set_selected_landmark_id(None)


    def set_selected_landmark_id(self, landmark_id):

        if self.selected_landmark_id != landmark_id:

            # verify that the requested landmark exists
            if landmark_id is not None and landmark_id not in self.landmarks.keys():
                rospy.logerr(f"Selected Landmark ID {landmark_id} does not exist, setting selection to None")
                landmark_id = None

            self.selected_landmark_id = landmark_id

            # select item matching landmark_id and deselect all other items
            for index in range(0, self.widget_list.count()):
                item = self.widget_list.item(index)
                if landmark_id == item.landmarkId:
                    item.setSelected(True)
                else:
                    item.setSelected(False)
                    
            # publish selected landmark            
            if landmark_id is None:
                self.pub_selected_landmark.publish(Int32(-1))
            else:
                self.pub_selected_landmark.publish(Int32(landmark_id))


    # def get_selected_landmarks(self):
    #     selectedLandmarks = []
    #     for item in self.widget_list.selectedItems():
    #         selectedLandmarks.append(self.landmarks[item.landmarkId])
    #     return selectedLandmarks
    

    ### Widget Base Methods
    
    def set_state(self, settings: GUISettingsResponse):
        
        state_change = WidgetBase.set_state(self, settings)

        # landmark visibility
        if settings.landmark_visibility != self.landmark_visibility_options[self.landmark_visibility_combo.currentIndex()]:
            try:
                index = self.landmark_visibility_options.index(settings.landmark_visibility)
                self.landmark_visibility_combo.setCurrentIndex(index)
            except ValueError as e:
                rospy.logerr(traceback.format_exc())
            state_change = True

        # occlusion control
        if settings.show_occluded_landmarks != self.show_occluded_landmarks_checkbox.isChecked():
            self.show_occluded_landmarks_checkbox.setChecked(settings.show_occluded_landmarks)
            state_change = True

        # depth limit control
        if settings.limit_landmark_visibility_depth != self.limit_landmark_depth_checkbox.isChecked():
            self.limit_landmark_depth_checkbox.setChecked(settings.limit_landmark_visibility_depth)
            self.process_limit_landmark_depth_checkbox_changed()
            state_change = True

        # max depth
        if settings.landmark_max_depth_ft != self.landmark_max_depth_dspinbox.value():
            self.landmark_max_depth_dspinbox.setValue(settings.landmark_max_depth_ft)
            state_change = True

        # landmark shape
        if settings.landmark_shape != self.landmark_shape_options[self.landmark_shape_combo.currentIndex()]:
            try:
                index = self.landmark_shape_options.index(settings.landmark_shape)
                self.landmark_shape_combo.setCurrentIndex(index)
            except ValueError as e:
                rospy.logerr(traceback.format_exc())
            state_change = True

        # landmark scaling
        if settings.landmark_scaling != self.landmark_scaling_options[self.landmark_scaling_combo.currentIndex()]:
            try:
                index = self.landmark_scaling_options.index(settings.landmark_scaling)
                self.landmark_scaling_combo.setCurrentIndex(index)
            except ValueError as e:
                rospy.logerr(traceback.format_exc())
            self.process_landmark_scaling_combo_changed()
            state_change = True

        # landmark size
        if settings.landmark_size != self.landmark_size_dspinbox.value():
            self.landmark_size_dspinbox.setValue(settings.landmark_size)
            state_change = True

        # landmark blink enable
        if settings.landmark_blink_enable != self.blink_checkbox.isChecked():
            self.blink_checkbox.setChecked(settings.landmark_blink_enable)
            self.process_blink_checkbox_changed()
            state_change = True

        # landmark blink rate
        if settings.landmark_blink_rate != self.blink_rate_dspinbox.value():
            self.blink_rate_dspinbox.setValue(settings.landmark_blink_rate)
            state_change = True

        # landmark elevation clipping
        if settings.landmark_shape_elevation_clipping != self.clip_height_checkbox.isChecked():
            self.clip_height_checkbox.setChecked(settings.landmark_shape_elevation_clipping)
            state_change = True

        # landmark load from file default directory
        if settings.default_landmark_load_dir != self.default_landmark_load_dir:
            self.default_landmark_load_dir = settings.default_landmark_load_dir
            state_change = True

        return state_change


    def get_state(self, settings):

        settings = WidgetBase.get_state(self, settings)

        # landmark visibility
        settings.landmark_visibility = self.landmark_visibility_options[self.landmark_visibility_combo.currentIndex()]
        # occlusion control
        settings.show_occluded_landmarks = self.show_occluded_landmarks_checkbox.isChecked()
        # visible depth control
        settings.limit_landmark_visibility_depth = self.limit_landmark_depth_checkbox.isChecked()
        # max depth
        settings.landmark_max_depth_ft = self.landmark_max_depth_dspinbox.value()
        # landmark shape
        settings.landmark_shape = self.landmark_shape_options[self.landmark_shape_combo.currentIndex()]
        # landmark size
        settings.landmark_size = self.landmark_size_dspinbox.value()
        # landmark scaling
        settings.landmark_scaling = self.landmark_scaling_options[self.landmark_scaling_combo.currentIndex()]
        # landmark blink enable
        settings.landmark_blink_enable = self.blink_checkbox.isChecked()
        # landmark blink rate
        settings.landmark_blink_rate = self.blink_rate_dspinbox.value()
        # landmark elevation clipping
        settings.landmark_shape_elevation_clipping = self.clip_height_checkbox.isChecked()

        return settings
