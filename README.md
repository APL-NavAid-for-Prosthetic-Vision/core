# Core SLAMR01

## Description
* Development of core platform for the system including main method, user interface, and integrtion code for various sub-systems

## System
* Development has been done on a Jetson AGX Xavier running the following L4T version:
    * R32 (release), REVISION: 3.1, GCID: 18186506, BOARD: t186ref, EABI: aarch64
* The system runs Ubuntu 18.04

## Setup

### Install ROS from source
* In order to ensure that ROS works with Python 3, build it from source. Instructions to do so can be found here:
    * https://confluence.xrcs.jhuapl.edu/confluence/pages/viewpage.action?pageId=67534937
    * Note, I had runtime errors for cv2 in python.  
        * Create the file /etc/ld.so.conf.d/opencv.conf
        * Write /usr/local/opencv_v3.4.10/lib/ to file
        * sudo ld config -v

### Create project catkin workspace
* Create catkin workspace as usual
* sudo catkin config --init -DCMAKE_BUILD_TYPE=Release -DPYTHON_EXECUTABLE=/usr/bin/python3 --extend /opt/ros/melodic
* sudo catkin build

## Project Directory Structure

~~~
|-- slamr01_ws
    |-- build
    |-- devel
    |-- logs
    |-- src
        |-- core
        |-- vr
~~~