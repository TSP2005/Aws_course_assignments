import boto3
import os
from dotenv import load_dotenv

load_dotenv()

#script for installing Apache server in EC2 instance
user_script = '''#!/bin/bash
sudo apt-get update -y
sudo apt-get install apache2 -y
sudo systemctl start apache2
sudo systemctl enable apache2
sudo snap install aws-cli --classic
sudo chown -R www-data:www-data /var/www/html/
sudo chmod -R 777 /var/www/html/
# AWS credentials are loaded from environment variables
export AWS_DEFAULT_REGION="ap-south-1"
export AWS_DEFAULT_OUTPUT="json"
aws s3 cp s3://tspbucket2201213/website/me.html
aws s3 cp s3://tspbucket2201213/website/styles.css
sudo chown -R www-data:www-data /var/www/html/
sudo chmod -R 777 /var/www/html/
sudo systemctl restart apache2
'''

def create_security_group(ec2_client):
    # Fetch the default VPC ID
    vpc_response = ec2_client.describe_vpcs()
    default_vpc_id = None
    for vpc in vpc_response['Vpcs']:
        if vpc.get('IsDefault'):
            default_vpc_id = vpc['VpcId']
            break

    if not default_vpc_id:
        raise Exception("Default VPC not found. Please specify a VPC ID.")

    # Create a security group in the default VPC
    response = ec2_client.create_security_group(
        GroupName='instanceGroup',
        VpcId=default_vpc_id,
        Description='Security group for instance'
    )
    security_group_id = response['GroupId']
    print(f'Security Group Created {security_group_id}')

    ec2_client.authorize_security_group_ingress(
        GroupId=security_group_id,
        IpPermissions=[
            {
                'IpProtocol': 'tcp',
                'FromPort': 80,
                'ToPort': 80,
                'IpRanges': [{'CidrIp': '0.0.0.0/0'}],
            },
            {
                'IpProtocol': 'tcp',
                'FromPort': 22,
                'ToPort': 22,
                'IpRanges': [{'CidrIp': '0.0.0.0/0'}],
            }
        ]
    )
    return security_group_id

# Initialize boto3 clients
ec2_client = boto3.client(
    'ec2',
    region_name='ap-south-1',
    aws_access_kos.getenv('AWS_DEFAULT_REGION', 'ap-south-1'),
    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID_2'),
    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY_2')

# Create a security group and get its ID
# security_group_id = create_security_group(ec2_client)

# Launch EC2 instance
conn = ec2_client.run_instances(
    InstanceType='t2.micro',
    MaxCount=1,
    MinCount=1,
    ImageId='ami-0522ab6e1ddcc7055',
    KeyName='pranav',
    SecurityGroups=["instanceGroup"],
    UserData=user_script
)

instance_id = conn['Instances'][0]['InstanceId']
print(f'Launched an instance with ID: {instance_id}')

# Initialize ec2 resource with region
ec2_resource = boto3.resource(
    'ec2',
    region_name=os.getenv('AWS_DEFAULT_REGION', 'ap-south-1'),
    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID_1'),
    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY_1')
)

# Get the instance object
inst = ec2_resource.Instance(instance_id)

# Wait for the instance to be running
print('Waiting for the instance to reach running state...')
inst.wait_until_running()

inst.load()
print(f'Instance is running. Public DNS: {inst.public_dns_name}')

dns_name = inst.public_dns_name

print(f'You can access the website at: http://{dns_name}')