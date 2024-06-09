import os

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import rospy

from widget_base import WidgetBase
from std_srvs.srv import *
from core.srv import GUISettingsRequest, GUISettingsResponse

class ExecutiveControl(WidgetBase, QGroupBox):

    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self)
        
        self.build_widget()


    def build_widget(self):

        self.widget_initialized = False

        self.default_gui_preset_file_dir = "/"
        self.preset_file = None

        # enable feedback checkbox
        self.feedback_enable_checkbox = QCheckBox("Enable Feedback")
        self.feedback_enable_checkbox.clicked.connect(self.gui_state_changed)
        # apply preset button
        self.preset_button = QPushButton("Apply Preset")
        self.preset_button.clicked.connect(self.preset_button_clicked)
        self.preset_file_editor = QLineEdit("")
        self.preset_file_editor.setEnabled(False)
        
        # widget layout
        layout = QHBoxLayout()
        layout.addWidget(self.feedback_enable_checkbox)
        layout.addWidget(self.preset_button)
        layout.addWidget(self.preset_file_editor)
        self.setLayout(layout)

        self.widget_initialized = True


    #---------------------
    # Qt Slots
    #---------------------

    @pyqtSlot()
    def gui_state_changed(self):
        if self.widget_initialized:
            self.state_changed()

    @pyqtSlot()
    def preset_button_clicked(self):
        """
        Open a dialog to select a preset file and apply the preset values
        """

        # set the opening search directory
        if self.preset_file is None:
            # use default directory if no prior selection has been made
            search_dir = self.default_gui_preset_file_dir
        else:
            # otherwise, use the directory of the prior selected file
            search_dir = os.path.dirname(self.preset_file)

        # display file selector dialog
        self.preset_file, _ = QFileDialog.getOpenFileName(self, "Select Preset File", search_dir)
        # display user's selection
        self.preset_file_editor.setText(os.path.basename(self.preset_file))
        
        # apply preset if not empty
        if self.preset_file != '':
            self.apply_preset_file(self.preset_file)


    ### Widget Base Methods
    
    def get_state(self, settings: GUISettingsRequest):

        # pass call to child widgets
        settings = WidgetBase.get_state(self, settings)

        # feedback enable
        settings.feedback_enable = self.feedback_enable_checkbox.isChecked()

        return settings
    
    
    def set_state(self, settings: GUISettingsResponse):
        
        # pass call to child widgets
        state_change = WidgetBase.set_state(self, settings)

        # default preset file directory
        if settings.default_gui_preset_file_dir != self.default_gui_preset_file_dir:
            self.default_gui_preset_file_dir = settings.default_gui_preset_file_dir
            state_change = True

        # feedback enable
        if settings.feedback_enable != self.feedback_enable_checkbox.isChecked():
            self.feedback_enable_checkbox.setChecked(settings.feedback_enable)
            state_change = True

        return state_change
 