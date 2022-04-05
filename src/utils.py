import numpy as np
from math import *


def BuildXfm3D(R, t):
    """
    Builds 3D homogeneous transform from 3x3 rotation and translation
    Params:
      R  (3x3 np.array) rotation matrix 
      t  (3x1 np.array) translation vector
    Return:
      T (4x4 np.array) homogeneous transform matrix
    """
    T = np.zeros((4,4))
    T[:3,:3] = R
    T[:3,3] = t
    T[3,3] = 1
    return T


def ApplyXfm3D(T, v):
    """
    Applies 3D homogeneous transform to a 3D non-homogeneous vector
    Params:
      T  (4x4 np.array) homogeneous transform where
         T[:3,:3] is the 3x3 rotation matrix
         T[:3,3] is the 3x1 translation vector
      v  (3x1 np.array) 3D input vector to be transformed
    Return:
      v2 (3x1 np.array) 3D output vector
    """
    return T[:3,:3].dot(v) + T[:3,3]


def InverseXfm3D(T):
    """
    Compute the inverse of a 3D homogeneous transform
    Params:
      T  (4x4 np.array) homogeneous transform where
         T[:3,:3] is the 3x3 rotation matrix
         T[:3,3] is the 3x1 translation vector
    Return:
      inv(T) (4x4 np.array) inverse of T
    """
    Rinv = np.transpose(T[:3,:3])

    Tinv = np.zeros((4,4))
    Tinv[:3,:3] = Rinv
    Tinv[:3,3] = -Rinv.dot(T[:3,3])
    Tinv[3,3] = 1
    return Tinv


def RPY2Rot(rpy):
    """
    This function converts from {Roll, Pitch, Yaw} notation to a 3x3 rotation matrix

    NOTE: Roll, Pitch, Yaw XYZ about a fixed basis vectors for the axes (the RPY convention)
    is equivalent to the Euler ZYX convention for rotation about moving basis vectors
    while swapping the order of the rotation angles.

    Reference:  http://web.mit.edu/2.05/www/Handout/HO2.PDF
    """
    # precompute
    roll = rpy[0]
    pitch = rpy[1]
    yaw = rpy[2]
    cos_r, sin_r = cos(roll), sin(roll)
    cos_p, sin_p = cos(pitch), sin(pitch)
    cos_y, sin_y = cos(yaw), sin(yaw)
    # rotation matrix
    rot = np.array([
        [cos_y * cos_p, cos_y * sin_p * sin_r - sin_y * cos_r, cos_y * sin_p * cos_r + sin_y * sin_r],
        [sin_y * cos_p, sin_y * sin_p * sin_r + cos_y * cos_r, sin_y * sin_p * cos_r - cos_y * sin_r],
        [-sin_p, cos_p * sin_r, cos_p * cos_r]
    ])
    return rot


def Quat2Rot(quat):
    """
    This function converts from Quaternion (x,y,z,w) notation to a 3x3 rotation matrix
    """
    # precompute
    roll = rpy[0]
    pitch = rpy[1]
    yaw = rpy[2]
    cos_r, sin_r = cos(roll), sin(roll)
    cos_p, sin_p = cos(pitch), sin(pitch)
    cos_y, sin_y = cos(yaw), sin(yaw)
    # rotation matrix
    rot = np.array([
        [cos_y * cos_p, cos_y * sin_p * sin_r - sin_y * cos_r, cos_y * sin_p * cos_r + sin_y * sin_r],
        [sin_y * cos_p, sin_y * sin_p * sin_r + cos_y * cos_r, sin_y * sin_p * cos_r - cos_y * sin_r],
        [-sin_p, cos_p * sin_r, cos_p * cos_r]
    ])
    return rot


def DirfmQuat(R):
  x = R[0]
  y = R[1]
  z = R[2]
  w = R[3]
  V = []
  V.append(2 * (x * z - w * y))
  V.append(2 * (y * z + w * x))
  V.append(1 - 2 * (x * x + y * y))
  return V