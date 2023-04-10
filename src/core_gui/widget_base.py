
from core.srv import GUISettingsRequest
from core.srv import GUISettingsResponse
from core.msg import SetGuiSettings

from typing import Union

class WidgetBase():
    """
    This is a base class for widgets of this GUI, which defines a common
    interface for handling GUI state changes
    """
    
    def __init__(self, parent):
        """
        Arguments:
            parent   the WidgetBase-derived parent of this WidgetBase instance,
                     where all widgets making up the GUI are derived from WidgetBase
        """
        self.widget_parent = parent
        self.widget_children = []


    def state_changed(self):
        """
        This method should be called whenever a GUI value has been changed
        by the user. Widgets should handle this event by calling the state changed
        method of their parent such that the state change passes up the widget
        chain to the top-level GUI window which then handles the state change.
        """
        self.widget_parent.state_changed()


    def get_state(self, settings: GUISettingsRequest):
        """
        This method should update any fields of the settings argument
        that corresponds to the state of this widget and return the 
        updated settings
        """
        # propagate settings update down to children
        for child in self.widget_children:
            settings = child.get_state(settings)
        return settings


    def set_state(self, settings: Union[GUISettingsResponse, SetGuiSettings]):
        """
        This method should upate the widget state corresponding to
        any fields of the settings argument and return a boolean for
        whether or not any changes were actually made to the widget.

        Returns
            True:   at least 1 setting was updated
            False:  no settings changed
        """
        # propagate settings update down to children
        state_change = False
        for child in self.widget_children:
            if child.set_state(settings):
                state_change = True
        return state_change
    

    def get_gui_src_dir(self):
        return self.widget_parent.get_gui_src_dir()

    def set_min_display_depth(self, min_depth):
        self.widget_parent.set_min_display_depth(min_depth)

    def set_max_display_depth(self, max_depth):
        self.widget_parent.set_max_display_depth(max_depth)


    # -------------------------
    # Derived Class Method Templates
    # -------------------------

    # Derived classes should use the following template for get_state():
    """
    def get_state(self, settings: GUISettingsRequest):

        # propagate to widget children
        settings = WidgetBase.get_state(settings)

        # process for this widget
        # ...

        return settings
    """        

    # Derived classes should use the following template for set_state():
    """
    def set_state(self, settings: GUISettingsRequest):

        # propagate to widget children
        state_change = WidgetBase.set_state(settings)

        # process for this widget
        # ...

        return state_change
    """