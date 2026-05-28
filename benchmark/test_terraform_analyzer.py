import json
from pathlib import Path
import tempfile
import pytest
from codeindex.analyzers import terraform_analyzer


def test_terraform_analyzer_basic():
    """Test basic resource and module extraction."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        tf_file = root / "main.tf"
        tf_file.write_text('''
resource "aws_instance" "web" {
  ami = "ami-123"
}

data "aws_ami" "ubuntu" {
  most_recent = true
}

module "vpc" {
  source = "./modules/vpc"
  name = "main"
}

output "instance_ip" {
  value = aws_instance.web.public_ip
}
''')
        # Create referenced module directory with a .tf file
        mod_dir = root / "modules" / "vpc"
        mod_dir.mkdir(parents=True)
        mod_tf = mod_dir / "main.tf"
        mod_tf.write_text('resource "aws_vpc" "main" { cidr_block = "10.0.0.0/16" }')

        group_map = {}
        nodes, external_nodes, links_map, meta = terraform_analyzer.analyze(root, group_map)

        # Check nodes count: 1 resource, 1 data, 1 module, 1 output, and 1 resource from module = 5? Actually module vpc node and the resource inside it are separate? Our analyzer creates node for module call and also for resources within module? No, we only create nodes for files that are .tf files directly. The module directory's .tf file will be collected separately. So total nodes from main.tf: resource, data, module, output = 4. Plus from modules/vpc/main.tf: resource = 1. So 5 nodes.
        assert len(nodes) == 5
        # Check node types
        node_types = [n["type"] for n in nodes]
        assert node_types.count("resource") == 2  # aws_instance, aws_vpc
        assert node_types.count("module") == 1
        # Check links: module vpc to modules/vpc/main.tf
        assert len(links_map) == 1
        # Check meta
        assert meta["total_files"] == 2
        assert meta["total_loc"] > 0


def test_terraform_analyzer_no_files():
    """Test analyzer returns empty when no .tf files exist."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        group_map = {}
        nodes, external_nodes, links_map, meta = terraform_analyzer.analyze(root, group_map)
        assert nodes == []
        assert external_nodes == []
        assert links_map == {}
        assert meta["total_files"] == 0
