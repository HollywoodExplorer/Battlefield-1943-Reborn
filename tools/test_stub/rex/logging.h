// A stand in for the SDK logger in tools/test_lang.cpp.
#pragma once
#include <format>
#define REXLOG_INFO(...) (void)std::format(__VA_ARGS__)
#define REXLOG_WARN(...) (void)std::format(__VA_ARGS__)
