"""
Auto-Scaling Module for Prime Number Calculator API
VCC Assignment 3 - Jafar Sadiq A (M25AI2113)

Manages the lifecycle of AWS EC2 instances for horizontal scaling.
When the prime number computation service is under heavy load, this module
launches additional EC2 instances and configures them to run the API.
When load subsides, instances are terminated to reduce costs.
"""

import os
import time

import boto3
from botocore.exceptions import ClientError

# AWS Configuration Constants
AWS_REGION_NAME = "us-east-1"
EC2_INSTANCE_TYPE = "t2.micro"
EC2_AMI_ID = "ami-0c7217cdde317cfec"  # Ubuntu 22.04 LTS (us-east-1)
EC2_KEY_PAIR_NAME = "prime-calc-key"
EC2_SECURITY_GROUP_ID = "sg-0ee23050f302a9b84"

# Path to the user data startup script
USER_DATA_SCRIPT_PATH = os.path.join(
    os.path.dirname(__file__), "..", "deployment", "user_data.sh"
)


def read_user_data_script() -> str:
    """
    Read the EC2 user data startup script from the deployment directory.

    Returns:
        The contents of the user_data.sh script as a string.
    """
    user_data_file_path = os.path.abspath(USER_DATA_SCRIPT_PATH)
    print(f"[AUTO_SCALE] Reading user data script from: {user_data_file_path}")

    try:
        with open(user_data_file_path, "r") as user_data_file_handle:
            user_data_script_content = user_data_file_handle.read()
        print("[AUTO_SCALE] User data script loaded successfully.")
        return user_data_script_content
    except FileNotFoundError:
        print(f"[AUTO_SCALE] ERROR: User data script not found at {user_data_file_path}")
        return ""


def launch_cloud_instance() -> dict | None:
    """
    Launch a new EC2 instance configured to run the Prime Number Calculator API.

    The instance is launched with the user_data.sh startup script, which
    automatically installs dependencies and starts the FastAPI application.

    Returns:
        A dictionary containing the instance_id and public_ip_address of the
        newly launched instance, or None if the launch fails.
    """
    print("[AUTO_SCALE] ================================================")
    print("[AUTO_SCALE] Initiating new EC2 instance launch sequence...")
    print(f"[AUTO_SCALE] Region: {AWS_REGION_NAME}")
    print(f"[AUTO_SCALE] Instance Type: {EC2_INSTANCE_TYPE}")
    print(f"[AUTO_SCALE] AMI ID: {EC2_AMI_ID}")
    print("[AUTO_SCALE] ================================================")

    user_data_script_content = read_user_data_script()

    try:
        ec2_client_session = boto3.client("ec2", region_name=AWS_REGION_NAME)

        launch_response_object = ec2_client_session.run_instances(
            ImageId=EC2_AMI_ID,
            InstanceType=EC2_INSTANCE_TYPE,
            KeyName=EC2_KEY_PAIR_NAME,
            SecurityGroupIds=[EC2_SECURITY_GROUP_ID],
            MinCount=1,
            MaxCount=1,
            UserData=user_data_script_content,
            TagSpecifications=[
                {
                    "ResourceType": "instance",
                    "Tags": [
                        {
                            "Key": "Name",
                            "Value": "PrimeCalculator-AutoScaled",
                        },
                        {
                            "Key": "Project",
                            "Value": "VCC-Assignment-3-PrimeCalculator",
                        },
                        {
                            "Key": "Student",
                            "Value": "Jafar-Sadiq-A-M25AI2113",
                        },
                    ],
                }
            ],
        )

        launched_instance_id = launch_response_object["Instances"][0]["InstanceId"]
        print(f"[AUTO_SCALE] Instance launched with ID: {launched_instance_id}")
        print("[AUTO_SCALE] Waiting for instance to reach 'running' state...")

        ec2_resource_handle = boto3.resource("ec2", region_name=AWS_REGION_NAME)
        instance_resource_object = ec2_resource_handle.Instance(launched_instance_id)  # type: ignore[attr-defined]
        instance_resource_object.wait_until_running()
        instance_resource_object.reload()

        instance_public_ip_address = instance_resource_object.public_ip_address
        print(f"[AUTO_SCALE] Instance is now RUNNING.")
        print(f"[AUTO_SCALE] Instance ID: {launched_instance_id}")
        print(f"[AUTO_SCALE] Public IP: {instance_public_ip_address}")
        print(
            f"[AUTO_SCALE] API will be available at: "
            f"http://{instance_public_ip_address}:8000"
        )

        instance_details_dictionary = {
            "instance_id": launched_instance_id,
            "public_ip_address": instance_public_ip_address,
        }

        return instance_details_dictionary

    except ClientError as aws_client_error:
        error_message_text = aws_client_error.response["Error"]["Message"]
        print(f"[AUTO_SCALE] AWS ERROR: {error_message_text}")
        return None
    except Exception as unexpected_error:
        print(f"[AUTO_SCALE] UNEXPECTED ERROR: {str(unexpected_error)}")
        return None


def terminate_cloud_instance(instance_id_to_terminate: str) -> bool:
    """
    Terminate the specified EC2 instance to scale down resources.

    Args:
        instance_id_to_terminate: The AWS instance ID to terminate.

    Returns:
        True if the instance was successfully terminated, False otherwise.
    """
    print(f"[AUTO_SCALE] ================================================")
    print(f"[AUTO_SCALE] Initiating termination of instance: {instance_id_to_terminate}")
    print(f"[AUTO_SCALE] ================================================")

    try:
        ec2_client_session = boto3.client("ec2", region_name=AWS_REGION_NAME)

        termination_response_object = ec2_client_session.terminate_instances(
            InstanceIds=[instance_id_to_terminate]
        )

        current_instance_state = (
            termination_response_object["TerminatingInstances"][0]["CurrentState"]["Name"]
        )
        print(
            f"[AUTO_SCALE] Instance {instance_id_to_terminate} state: {current_instance_state}"
        )

        print("[AUTO_SCALE] Waiting for instance to fully terminate...")
        ec2_resource_handle = boto3.resource("ec2", region_name=AWS_REGION_NAME)
        instance_resource_object = ec2_resource_handle.Instance(instance_id_to_terminate)  # type: ignore[attr-defined]
        instance_resource_object.wait_until_terminated()

        print(
            f"[AUTO_SCALE] Instance {instance_id_to_terminate} has been "
            f"successfully terminated."
        )
        return True

    except ClientError as aws_client_error:
        error_message_text = aws_client_error.response["Error"]["Message"]
        print(f"[AUTO_SCALE] AWS ERROR during termination: {error_message_text}")
        return False
    except Exception as unexpected_error:
        print(f"[AUTO_SCALE] UNEXPECTED ERROR during termination: {str(unexpected_error)}")
        return False


if __name__ == "__main__":
    import sys
    import json

    if len(sys.argv) < 2:
        print("Usage: python auto_scale.py [launch|terminate <instance_id>|test]")
        sys.exit(1)

    action_command = sys.argv[1].lower()

    if action_command == "launch":
        launched_instance_details = launch_cloud_instance()
        if launched_instance_details is not None:
            # Print JSON on final line so the monitor can parse it
            print(json.dumps(launched_instance_details))
        else:
            print("[AUTO_SCALE] Launch failed.")
            sys.exit(1)

    elif action_command == "terminate":
        if len(sys.argv) < 3:
            print("[AUTO_SCALE] ERROR: instance_id required for terminate.")
            sys.exit(1)
        target_instance_id = sys.argv[2]
        termination_result = terminate_cloud_instance(
            instance_id_to_terminate=target_instance_id
        )
        if not termination_result:
            sys.exit(1)

    elif action_command == "test":
        print("[AUTO_SCALE] Running auto-scale module in standalone test mode...")
        launched_instance_details = launch_cloud_instance()
        if launched_instance_details is not None:
            print(f"[AUTO_SCALE] Instance ID: {launched_instance_details['instance_id']}")
            print(f"[AUTO_SCALE] Public IP: {launched_instance_details['public_ip_address']}")
            print("[AUTO_SCALE] Waiting 30 seconds before terminating...")
            time.sleep(30)
            terminate_cloud_instance(
                instance_id_to_terminate=launched_instance_details["instance_id"]
            )
        else:
            print("[AUTO_SCALE] Test instance launch failed.")

    else:
        print(f"[AUTO_SCALE] Unknown action: {action_command}. Use 'launch', 'terminate', or 'test'.")
        sys.exit(1)
