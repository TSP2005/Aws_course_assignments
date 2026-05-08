import boto3
import os
from dotenv import load_dotenv
import time
from pprint import pprint

load_dotenv()

user_script_ubuntu = f'''#!/bin/bash
sudo apt-get update -y
sudo apt-get install apache2 -y
sudo systemctl start apache2
sudo systemctl enable apache2
sudo systemctl restart apache2
'''

user_script_amazon_linux = f'''#!/bin/bash
yum update -y
yum install -y httpd
systemctl start httpd
systemctl enable httpd
systemctl restart httpd'''

ec2 = boto3.client("ec2",
                   os.getenv('AWS_DEFAULT_REGION', 'ap-south-1'),
                   aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID_1'),
                   aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY_1')
                   )

print("Launching 2 Ubuntu and 1 Amazon Linux t2.micro instances")

ubuntu = ec2.run_instances(InstanceType="t2.micro",
                           MaxCount=2,
                           MinCount=2,
                           ImageId="ami-0522ab6e1ddcc7055",
                           KeyName="pranav",
                           SecurityGroups=["pythonInstanceGroup"],
                           UserData=user_script_ubuntu,
                           )

linux = ec2.run_instances(InstanceType="t2.micro",
                          MaxCount=1,
                          MinCount=1,
                          ImageId="ami-0e53db6fd757e38c7",
                          KeyName="pranav",
                          SecurityGroups=["pythonInstanceGroup"],
                          UserData=user_script_amazon_linux,
                          )

u_instance_id_1 = ubuntu["Instances"][0]["InstanceId"]
u_instance_id_2 = ubuntu["Instances"][1]["InstanceId"]
al_instance_id = linux["Instances"][0]["InstanceId"]

ec2_resource = boto3.resource('ec2')
u_inst_1 = ec2_resource.Instance(u_instance_id_1)
u_inst_2 = ec2_resource.Instance(u_instance_id_2)
al_inst = ec2_resource.Instance(al_instance_id)

print("Waiting for all the instances to get into running state.....")
al_inst.wait_until_running()

running_instances = ec2_resource.instances.filter(Filters=[{
    "Name": "instance-state-name",
    "Values": ["running"]
}])
running_ids = []
print(f"List of Running Instances: ")
for instance in running_instances:
    print(instance.id)
    running_ids.append(instance.id)

waiter = ec2.get_waiter("instance_status_ok")
print("Waiting for instance status checks to pass..")
waiter.wait(InstanceIds=running_ids)
print("All status checks for instances have passed.")

health_stats = ec2.describe_instance_status(InstanceIds=running_ids)

for stat in health_stats["InstanceStatuses"]:
    print(f"Status of Instance({stat["InstanceId"]}): \nInstance Status: {stat["InstanceStatus"]["Status"]}"
          f"\nSystem Status: {stat["SystemStatus"]["Status"]}\n")

print(f"HTTP Server is hosted Successfully. You can access it here: http://{al_inst.public_dns_name}")

time.sleep(120)

response = ec2.stop_instances(InstanceIds=running_ids)
pprint(f"Stopping instances: {response['StoppingInstances']}")

time.sleep(30)

response = ec2.terminate_instances(InstanceIds=running_ids)
time.sleep(60)
pprint(f"Terminating instances: {response['TerminatingInstances']}")