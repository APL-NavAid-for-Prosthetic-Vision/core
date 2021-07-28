#ifndef CORE_USER_FEEDBACK_OBSTACLE_ANNOUNCER_NODE_H
#define CORE_USER_FEEDBACK_OBSTACLE_ANNOUNCER_NODE_H

// Imports
#include <string>
#include <iostream>
#include <experimental/filesystem>

// ROS
#include <ros/ros.h>
#include <tf/transform_listener.h>
#include <geometry_msgs/PoseArray.h>
#include "audio_3D/Wav3D.h"
#include "core_user_feedback/Object.h"
#include "core_user_feedback/Objects.h"

class ObstacleAnnouncerNode
{
    private:
        ros::NodeHandle *n;
        Wav3D *audio_source; // Audio Source
        bool playing; // Currently playing sound
        bool play; // Allow sound to play
        double time_prev; // Last time a point was received
        double time_now; // Current time
        tf::TransformListener listener; // TF Listener
        std::string frame; // TF Frame

        // Audio files
        std::vector<ALuint> obstacle_buffers;

        // Prev message
        std::vector<double> prev_dists;


    public:
        ObstacleAnnouncerNode(ros::NodeHandle * nh_);

        ~ObstacleAnnouncerNode();

        void obstaclesCallback(const core_user_feedback::Objects& msg);
};

#endif