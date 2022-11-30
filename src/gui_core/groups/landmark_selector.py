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



################################################################################
# Group for frame sequence window
################################################################################
class LandmarkSelector(WidgetBase, QGroupBox):

    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Landmark Control")

        # Access to entire gui
        self.experiment_tab = parent

        self.build_widget()
        
        # Color table for list icons
        self.COLORTABLE=[]
        for i in range(256): self.COLORTABLE.append(qRgb(i,i,i))

        self.prior_selection = None
        self.landmarks = {}

        # ROS publishers 
        self.pub_selected_landmark = rospy.Publisher("/core/set_selected_landmark", Int32, queue_size=1)


    def build_widget(self):

        # initialized variable prevents sending GUI state changes for value initialization
        # while building GUI
        self.widget_initialized = False

        # Landmark Settings Group
        landmark_settings_group = QGroupBox("Landmark Settings")
        # landmark type
        self.landmark_types = [            
            'Point',
            'Pillar'
        ]

        self.landmark_scaling_options = [
            'Fixed', 
            'Dynamic'
        ]

        landmark_type_label = QLabel("Landmark Type: ")
        self.landmark_type_combo = QComboBox()
        self.landmark_type_combo.insertItems(0, self.landmark_types)
        self.landmark_type_combo.currentIndexChanged.connect(self.gui_state_changed)
        self.landmark_type_combo.setCurrentIndex(0)

        landmark_scaling_label = QLabel("Landmark Scaling: ")
        self.landmark_scaling_combo = QComboBox()
        self.landmark_scaling_combo.insertItems(0, self.landmark_scaling_options)
        self.landmark_scaling_combo.currentIndexChanged.connect(self.gui_state_changed)
        self.landmark_scaling_combo.setCurrentIndex(0)

        landmark_settings_layout = QGridLayout()
        landmark_settings_layout.addWidget(landmark_type_label, 0, 0, 1, 1, Qt.AlignRight)
        landmark_settings_layout.addWidget(self.landmark_type_combo, 0, 1, 1, 1)
        landmark_settings_layout.addWidget(landmark_scaling_label, 1, 0, 1, 1, Qt.AlignRight)
        landmark_settings_layout.addWidget(self.landmark_scaling_combo, 1, 1, 1, 1)
        landmark_settings_group.setLayout(landmark_settings_layout)

        # Landmark Selector Group
        # landmark name widget
        landmark_selector_group = QGroupBox("Landmark Selector")
        self.landmark_line_edit = QLineEdit("")
        change_frame_button = QPushButton("Change Name")
        change_frame_button.clicked.connect(self.changeFrameNameClicked)
        landmark_selector_layout = QGridLayout()
        landmark_selector_layout.addWidget(self.landmark_line_edit, 0, 0, 1, 1)
        landmark_selector_layout.addWidget(change_frame_button, 0, 1, 1, 1)
        # landmark selector widget
        self.widget_list = QListWidget()
        #self.widget_list.setSelectionMode(QAbstractItemView.MultiSelection)
        self.widget_list.setIconSize(QSize(100, 100))
        self.widget_list.itemClicked.connect(self.item_clicked)
        #self.widget_list.itemDoubleClicked.connect(self.deselect)
        #self.widget_list.currentItemChanged.connect(self.currentItemChanged)
        self.widget_list.setDragDropMode(QAbstractItemView.InternalMove)
        self.widget_list.model().rowsMoved.connect(self.rowsMoved)
        landmark_selector_layout.addWidget(self.widget_list, 1, 0, 1, 2)
        landmark_selector_group.setLayout(landmark_selector_layout)

        # widget layout
        layout = QVBoxLayout()
        layout.addWidget(landmark_settings_group, 1)
        layout.addWidget(landmark_selector_group, 6)
        self.setLayout(layout)

        self.widget_initialized = True


    ### List callbacks
    # Rows moved (due to drag and drop)
    def rowsMoved(self, sourceParent, sourceStart, sourceEnd, destinationParent, destinationRow):

        # Modify widget indexing
        start = min(sourceStart, destinationRow)
        end = max(sourceStart, destinationRow)
        if destinationRow < sourceStart: end += 1
        for i in range(start, end):
            item = self.widget_list.item(i)
            item.setText(str(i+1) + ": " + item.text().split(": ",1)[1])    


    def item_clicked(self, item: QListWidgetItem):
        
        if self.experiment_tab.nav_control.goal_landmark_radio.isChecked():
            self.experiment_tab.nav_control.set_goal(item)
        
        # select item
        if self.prior_selection is None or self.prior_selection != item.landmarkId:
            self.pub_selected_landmark.publish(Int32(item.landmarkId))
            self.prior_selection = item.landmarkId
        # deselect item
        else:
            item.setSelected(False)
            self.pub_selected_landmark.publish(Int32(-1))
            self.prior_selection = None
        

    # def deselect(self, item):
    #     item.setSelected(False)
    #     msg = Int32(-1)
    #     self.pub_selected_landmark.publish(msg)


    # Current Item Changed (due to selecting new item, adding/deleting items)
    def currentItemChanged(self, curr_item, prev_item):

        # Get current row
        row = self.widget_list.row(curr_item)
        if row == -1: return

        if self.experiment_tab.nav_control.goal_landmark_radio.isChecked():
            self.experiment_tab.nav_control.set_goal()
        
        #TODO edit name of landmark that shows up in landmark name edit area
        #self.landmark_line_edit.setText(self.frame_sequence[row]["frame_name"])


    ### Button Callbacks
    # change name button 
    def changeFrameNameClicked(self):

        # Get current row and item
        row = self.widget_list.currentRow()
        items = self.widget_list.selectedItems()
        if len(items) == 0:
            return

        # Update name in frame sequence and widget list
        for item in items:
            item.setText(item.text().split(": ",1)[0] + ": " + self.landmark_line_edit.text())


    ### Helper functions
    # add frame to sequence
    def addAruco(self, aruco_name, id):

        # Get current row
        row = self.widget_list.currentRow()

        #Create icon from aruco tag
        aruco_dir = os.path.join(self.get_gui_src_dir(), 'aruco_tags')
        aruco_file = f'aruco-{str(id)}.jpg'
        with open(os.path.join(aruco_dir, aruco_file), 'rb') as f:
            img = f.read()
        qimg = QImage()
        qimg.loadFromData(img)
        qpix = QPixmap.fromImage(qimg)
        qpix = qpix.scaled(75, 75, Qt.KeepAspectRatio)
        qicon = QIcon(qpix)

        # Add new item to widget list
        #item = QListWidgetItem(str(row+2) + ": " + aruco_name)
        item = QListWidgetItem(qicon, str(row+2) + ": " + aruco_name)
        item.landmarkId = id
        self.widget_list.insertItem(row+1, item)

        # Set current row to new item
        #self.widget_list.setCurrentRow(row+1)

        # # Change info text
        # self.info.setText("Landmark " + str(row+2) + " of  " + str(self.widget_list.count()))

        # Renumber widget list
        for i in range(row+2, self.widget_list.count()):
            item = self.widget_list.item(i)
            item.setText(str(i+1) + ": " + item.text().split(": ",1)[1])


    def get_selected_landmarks(self):
        selectedLandmarks = []
        for item in self.widget_list.selectedItems():
            selectedLandmarks.append(self.landmarks[item.landmarkId])
        return selectedLandmarks


    def set_landmarks(self, msg: Landmarks):
        """
        Set list of landmarks shown on GUI

            NOTE: this method only adds new landmarks that are not already 
                  in the landmark list; it does not remove landmarks already
                  added to the list even if they are not in the landmarks
                  argument.
        """
        
        for landmark in msg.landmarks:
            if landmark.landmarkId not in self.landmarks.keys():
                self.addAruco(f"Aruco {str(landmark.landmarkId)}", landmark.landmarkId)
            self.landmarks[landmark.landmarkId] = landmark
    
    def set_state(self, settings):
        
        state_change = WidgetBase.set_state(self, settings)
        if settings.landmark_type == 'point':
            self.landmark_type_combo.setCurrentIndex(0)
            state_change = True
        elif settings.landmark_type == 'pillar':
            self.landmark_type_combo.setCurrentIndex(1)
            state_change = True

        if settings.landmark_scaling == 'fixed':
            self.landmark_scaling_combo.setCurrentIndex(0)
            state_change = True
        elif settings.landmark_scaling == 'dynamic':
            self.landmark_scaling_combo.setCurrentIndex(1)
            state_change = True

        return state_change

    def get_state(self, settings):

        settings = WidgetBase.get_state(self, settings)
        if self.landmark_type_combo.currentIndex() == 0:
            settings.landmark_type = 'point'
        elif self.landmark_type_combo.currentIndex() == 1:
            settings.landmark_type = 'pillar'
        if self.landmark_scaling_combo.currentIndex() == 0:
            settings.landmark_scaling = 'fixed'
        elif self.landmark_scaling_combo.currentIndex() == 1:
            settings.landmark_scaling = 'dynamic'
        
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