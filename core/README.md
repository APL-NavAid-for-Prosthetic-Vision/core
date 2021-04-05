# CORE

## Description
Contains main nodes and launch files

## Run GUI and argus video output on laptop
* plug in mobile monitor or argus system to hdmi->ntsc converter from laptop
* ensure second monitor output is 720x480
    * xrandr - q
        * note second monitor name and resolution
    * if it's not, set it 
        * xrandr --auto --output second_monitor_name --mode 720x480
* cd ~/Documents/slmar01_ws
* source devel/setup.bash
* roslaunch core argus_gui.launch

## Run GUI on laptop and argus video output on jetson
* connect jetson and laptop to same network with appropriate static IPs (see setup guides)
* plug in mobile monitor or argus system to hdmi->ntsc converter from jetson
* ensure second monitor output is 720x480 (on jetson)
    * xrandr - q
        * note second monitor name and resolution
    * if it's not, set it 
        * xrandr --auto --output second_monitor_name --mode 720x480
* terminal 1
    * slamr01jxssh
    * slamr01jxros
    * cd ~/Documents/slamr01_ws
    * source devel/setup.bash
    * roslaunch core argus.launch
* terminal 2
    * slamr01jxros
    * cd ~/Documents/slamr01_ws
    * source devel/setup.bash
    * roslaunch core gui.launch