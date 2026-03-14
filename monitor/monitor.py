"""
Resource Monitor for Prime Number Calculator API
VCC Assignment 3 - Jafar Sadiq A (M25AI2113)

Continuously monitors system resources (CPU, RAM, Disk) and triggers
auto-scaling actions when thresholds are breached. Designed to work
in tandem with the auto_scale.py module for cloud-based scaling.
"""

import time
import subprocess
import sys
import os
import json

import psutil

# Path to the auto_scale module for subprocess invocation
_SCALE_SCRIPT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "scaling", "auto_scale.py")
)

# Monitoring configuration constants
POLLING_INTERVAL_SECONDS = 5
SCALE_UP_THRESHOLD_PERCENT = 75.0
SCALE_DOWN_THRESHOLD_PERCENT = 50.0

# Track the state of any launched cloud instances
active_instance_id = None
active_instance_ip = None
is_scaled_up = False


def check_system_resources():
    """
    Retrieve current system resource utilization metrics.

    Returns:
        A dictionary containing CPU usage percentage, memory usage percentage,
        and disk usage percentage.
    """
    cpu_usage_percent = psutil.cpu_percent(interval=1)
    memory_info_object = psutil.virtual_memory()
    memory_usage_percent = memory_info_object.percent
    disk_info_object = psutil.disk_usage("/")
    disk_usage_percent = disk_info_object.percent

    resource_metrics_dictionary = {
        "cpu_usage_percent": cpu_usage_percent,
        "memory_usage_percent": memory_usage_percent,
        "disk_usage_percent": disk_usage_percent,
    }

    return resource_metrics_dictionary


def evaluate_scaling_decision(resource_metrics_dictionary: dict):
    """
    Evaluate whether the system should scale up or scale down based on
    the current resource usage metrics.

    Args:
        resource_metrics_dictionary: Dictionary with cpu, memory, and disk usage.

    Returns:
        A string indicating the scaling action: 'scale_up', 'scale_down', or 'no_action'.
    """
    cpu_usage_percent = resource_metrics_dictionary["cpu_usage_percent"]
    memory_usage_percent = resource_metrics_dictionary["memory_usage_percent"]
    disk_usage_percent = resource_metrics_dictionary["disk_usage_percent"]

    # Scale up if ANY metric exceeds the upper threshold
    any_metric_exceeds_threshold = (
        cpu_usage_percent > SCALE_UP_THRESHOLD_PERCENT
        or memory_usage_percent > SCALE_UP_THRESHOLD_PERCENT
        or disk_usage_percent > SCALE_UP_THRESHOLD_PERCENT
    )

    # Scale down only if ALL metrics are below the lower threshold
    all_metrics_below_threshold = (
        cpu_usage_percent < SCALE_DOWN_THRESHOLD_PERCENT
        and memory_usage_percent < SCALE_DOWN_THRESHOLD_PERCENT
        and disk_usage_percent < SCALE_DOWN_THRESHOLD_PERCENT
    )

    if any_metric_exceeds_threshold:
        return "scale_up"
    elif all_metrics_below_threshold:
        return "scale_down"
    else:
        return "no_action"


def launch_cloud_instance():
    """Launch a cloud instance via the auto_scale script (subprocess)."""
    result = subprocess.run(
        [sys.executable, _SCALE_SCRIPT, "launch"],
        capture_output=True, text=True,
    )
    print(result.stdout)
    if result.returncode != 0:
        print(result.stderr)
        return None
    # Try to parse JSON result from last line of stdout
    for line in reversed(result.stdout.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                pass
    return None


def terminate_cloud_instance(instance_id_to_terminate):
    """Terminate a cloud instance via the auto_scale script (subprocess)."""
    result = subprocess.run(
        [sys.executable, _SCALE_SCRIPT, "terminate", instance_id_to_terminate],
        capture_output=True, text=True,
    )
    print(result.stdout)
    if result.returncode != 0:
        print(result.stderr)
        return False
    return True


def execute_scale_up_action():
    """
    Execute the scale-up action by launching a new cloud instance
    to handle the increased computational load.
    """
    global active_instance_id, active_instance_ip, is_scaled_up

    if is_scaled_up:
        print("[MONITOR] Cloud instance already active. Skipping scale-up.")
        return

    print("[MONITOR] Resource threshold exceeded! Initiating cloud scale-up...")
    instance_launch_result = launch_cloud_instance()

    if instance_launch_result is not None:
        active_instance_id = instance_launch_result["instance_id"]
        active_instance_ip = instance_launch_result["public_ip_address"]
        is_scaled_up = True
        print(
            f"[MONITOR] Scale-up complete. Instance {active_instance_id} "
            f"running at {active_instance_ip}"
        )
    else:
        print("[MONITOR] Scale-up failed. Will retry on next polling cycle.")


def execute_scale_down_action():
    """
    Execute the scale-down action by terminating the active cloud instance
    once resource usage has normalized.
    """
    global active_instance_id, active_instance_ip, is_scaled_up

    if not is_scaled_up:
        return

    print("[MONITOR] All resources below threshold. Initiating cloud scale-down...")
    termination_success = terminate_cloud_instance(
        instance_id_to_terminate=active_instance_id
    )

    if termination_success:
        print(
            f"[MONITOR] Scale-down complete. Instance {active_instance_id} terminated."
        )
        active_instance_id = None
        active_instance_ip = None
        is_scaled_up = False
    else:
        print("[MONITOR] Scale-down failed. Will retry on next polling cycle.")


def run_continuous_monitoring_loop():
    """
    Main monitoring loop. Polls system resources at regular intervals
    and triggers scaling actions as needed.
    """
    print("[MONITOR] ================================================")
    print("[MONITOR] Prime Number Calculator - Resource Monitor")
    print("[MONITOR] VCC Assignment 3 - Jafar Sadiq A (M25AI2113)")
    print("[MONITOR] ================================================")
    print(f"[MONITOR] Polling interval: {POLLING_INTERVAL_SECONDS} seconds")
    print(f"[MONITOR] Scale-up threshold: {SCALE_UP_THRESHOLD_PERCENT}%")
    print(f"[MONITOR] Scale-down threshold: {SCALE_DOWN_THRESHOLD_PERCENT}%")
    print("[MONITOR] Starting continuous resource monitoring...\n")

    monitoring_cycle_count = 0

    try:
        while True:
            monitoring_cycle_count += 1
            resource_metrics_dictionary = check_system_resources()

            cpu_usage_percent = resource_metrics_dictionary["cpu_usage_percent"]
            memory_usage_percent = resource_metrics_dictionary["memory_usage_percent"]
            disk_usage_percent = resource_metrics_dictionary["disk_usage_percent"]

            print(
                f"[MONITOR] CPU: {cpu_usage_percent}% | "
                f"RAM: {memory_usage_percent}% | "
                f"Disk: {disk_usage_percent}%"
            )

            scaling_decision = evaluate_scaling_decision(resource_metrics_dictionary)

            if scaling_decision == "scale_up":
                print(
                    f"[MONITOR] WARNING: High resource usage detected at cycle "
                    f"{monitoring_cycle_count}!"
                )
                execute_scale_up_action()
            elif scaling_decision == "scale_down":
                execute_scale_down_action()

            time.sleep(POLLING_INTERVAL_SECONDS)

    except KeyboardInterrupt:
        print("\n[MONITOR] Monitoring stopped by user.")
        if is_scaled_up and active_instance_id:
            print("[MONITOR] Cleaning up: terminating active cloud instance...")
            terminate_cloud_instance(instance_id_to_terminate=active_instance_id)
        print("[MONITOR] Resource monitor shut down gracefully.")


if __name__ == "__main__":
    run_continuous_monitoring_loop()
