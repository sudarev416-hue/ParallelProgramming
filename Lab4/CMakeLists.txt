cmake_minimum_required(VERSION 4.3)

set(CUDAToolkit_ROOT "C:/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.5")
set(CMAKE_CUDA_COMPILER "C:/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.5/bin/nvcc.exe")

project(matrix_cuda LANGUAGES CXX CUDA)

set(CMAKE_CUDA_ARCHITECTURES 86)  # замените на архитектуру вашей видеокарты

add_executable(matrix_cuda_16 matrix_cuda.cu)
target_compile_definitions(matrix_cuda_16 PRIVATE TILE_SIZE=16)

add_executable(matrix_cuda_32 matrix_cuda.cu)
target_compile_definitions(matrix_cuda_32 PRIVATE TILE_SIZE=32)