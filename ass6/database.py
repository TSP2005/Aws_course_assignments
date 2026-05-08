import boto3
import os
from dotenv import load_dotenv

load_dotenv()

def create_rds_instance():
    security_group_id = os.getenv('SECURITY_GROUP_ID')
    if not security_group_id:
        raise ValueError("SECURITY_GROUP_ID environment variable is not set or is empty")

    response = rds.create_db_instance(
        DBInstanceIdentifier=os.getenv('RDS_INSTANCE_ID', 'Flask-Feedback-db'),
        MasterUsername=os.getenv('DB_USER', 'admin'),
        MasterUserPassword=os.getenv('DB_PASSWORD', 'password'),
        DBInstanceClass=os.getenv('RDS_INSTANCE_CLASS', 'db.t4g.micro'),
        Engine=os.getenv('RDS_ENGINE', 'mysql'),
        AllocatedStorage=int(os.getenv('RDS_ALLOCATED_STORAGE', '20')),
        VpcSecurityGroupIds=[security_group_id],
        PubliclyAccessible=True,
        DBName='portfolio_feedback',
    )
    print("Creating RDS instance...")

    waiter = rds.get_waiter('db_instance_available')
    waiter.wait(DBInstanceIdentifier=os.getenv('RDS_INSTANCE_ID', 'Flask-Feedback-db'))

    response = rds.describe_db_instances(DBInstanceIdentifier=os.getenv('RDS_INSTANCE_ID', 'Flask-Feedback-db'))

    db_instance = response['DBInstances'][0]
    endpoint = db_instance['Endpoint']['Address']
    port = db_instance['Endpoint']['Port']
    db_name = db_instance['DBName']
    master_username = db_instance['MasterUsername']
    print("RDS Instance Created Successfully.")

    db_uri = f"mysql://{master_username}:{'root'}@{endpoint}:{port}/{db_name}"
    print(db_uri)

    return db_uri

aws_access_key_id = os.getenv('AWS_ACCESS_KEY_ID_1')
aws_secret_access_key = os.getenv('AWS_SECRET_ACCESS_KEY_1')

ec2 = boto3.client('ec2',
                   os.getenv('AWS_DEFAULT_REGION', 'ap-south-1'),
                   aws_access_key_id=aws_access_key_id,
                   aws_secret_access_key=aws_secret_access_key
                   )

rds = boto3.client('rds',
                   os.getenv('AWS_DEFAULT_REGION', 'ap-south-1'),
                   aws_access_key_id=aws_access_key_id,
                   aws_secret_access_key=aws_secret_access_key
                   )

os.environ["DB_URI"] = create_rds_instance()

user_script = '''#!/bin/bash
# Update and install necessary packages
sudo apt update -y
sudo apt install -y python3-pip python3-venv nginx
sudo snap install aws-cli --classic

# AWS credentials should be injected from environment variables or IAM role
# export AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY from EC2 instance metadata
export AWS_DEFAULT_REGION="ap-south-1"
export AWS_DEFAULT_OUTPUT_FORMAT="json"

# Create directory for the Flask app and navigate to it
mkdir -p /home/ubuntu/flaskapp
cd /home/ubuntu/flaskapp

# Set up Python virtual environment
python3 -m venv venv
source venv/bin/activate

aws s3 cp s3://2201213buc/flaskapp /home/ubuntu/flaskapp --recursive

pip install -r requirements.txt

# Ensure the ownership and permissions are set correctly
sudo chown -R ubuntu:ubuntu /home/ubuntu/flaskapp
sudo chmod -R 755 /home/ubuntu/flaskapp

# Set up Gunicorn
sudo tee /etc/systemd/system/flaskapp.service > /dev/null <<EOF
[Unit]
Description=Gunicorn instance to serve flaskapp
After=network.target

[Service]
User=ubuntu
Group=www-data
WorkingDirectory=/home/ubuntu/flaskapp
Environment="PATH=/home/ubuntu/flaskapp/venv/bin"
ExecStart=/home/ubuntu/flaskapp/venv/bin/gunicorn --workers 3 --bind unix:/home/ubuntu/flaskapp/flaskapp.sock app:app

[Install]
WantedBy=multi-user.target
EOF

# Start and enable Gunicorn service
sudo systemctl start flaskapp
sudo systemctl enable flaskapp

# Fetch the public IP of the EC2 instance
TOKEN=$(curl -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600")
PUBLIC_IP=$(curl -H "X-aws-ec2-metadata-token: $TOKEN" -v http://169.254.169.254/latest/meta-data/public-ipv4)

sudo rm /etc/nginx/sites-enabled/default
# Configure Nginx
sudo tee /etc/nginx/sites-available/flaskapp > /dev/null <<EOF
server {
    listen 80;
    server_name $PUBLIC_IP;

    location / {
        include proxy_params;
        proxy_pass http://unix:/home/ubuntu/flaskapp/flaskapp.sock;
    }

    location /static/ {
        alias /home/ubuntu/flaskapp/static/;
    }
}
EOF

# Enable Nginx configuration
sudo ln -s /etc/nginx/sites-available/flaskapp /etc/nginx/sites-enabled
sudo nginx -t
sudo systemctl restart nginx

# Ensure permissions for the socket file
sudo chmod o+rx /home/ubuntu
sudo chmod o+rx /home/ubuntu/flaskapp

# Restart services
sudo systemctl restart flaskapp
'''

print("Launching an EC2 Instance")
conn = ec2.run_instances(InstanceType="t2.micro",
                         MaxCount=1,
                         MinCount=1,
                         ImageId="ami-0dee22c13ea7a9a67",
                         KeyName="mynewkeypair",
                         SecurityGroups=[
                             "sg-035a4e3d5713ea37b"
                         ],
                         UserData=user_script
                         )

instance_id = conn["Instances"][0]["InstanceId"]
print(f'Launched an instance with ID: {instance_id}')

ec2_resource = boto3.resource('ec2',
                              region_name='ap-south-1',
                              aws_access_key_id=aws_access_key_id,
                              aws_secret_access_key=aws_secret_access_key)
inst = ec2_resource.Instance(instance_id)

print("Waiting for the instance to reach running state....")
inst.wait_until_running()

inst.load()
print(f"Instance is running. Public DNS: {inst.public_dns_name}")

dns_name = inst.public_dns_name

print(f"You can access the website at: http://{dns_name}")