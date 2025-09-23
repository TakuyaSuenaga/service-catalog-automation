#!/usr/bin/env python3

import yaml
from typing import Optional
from awscli.customizations.cloudformation.yamlhelper import yaml_parse


def parse_product_template(content: str) -> dict:
    return yaml.safe_load(content) # type: ignore

def update_product_template(product_template: dict, ami_name: str, ami_id: str):
    print(product_template["Metadata"]["AmiUpdate"][0]["AmiName"])
    print(product_template["Metadata"]["AmiUpdate"][0]["ParameterName"])
    return product_template

def read_product_template(path: str) -> str:
    with open(path, "r") as f:
        return f.read() # type: ignore

def write_product_template(path: str, content: str):
    with open(path, "w") as f:
        f.write(content) # type: ignore

def get_parameter_name(yaml_file: str, ami_name: str) -> str:
    yaml_str = read_product_template(yaml_file)
    yaml_dict = yaml_parse(yaml_str)
    for ami_update in yaml_dict["Metadata"]["AmiUpdate"]:
        if ami_update["AmiName"] == ami_name:
            return ami_update["ParameterName"]
    return ""

def get_ami_id(yaml_file: str, parameter_name: str) -> str:
    yaml_str = read_product_template(yaml_file)
    yaml_dict = yaml_parse(yaml_str)
    return yaml_dict["Parameters"][parameter_name]["Default"]

def service_catalog_factory_product_template_version_update(yaml_file: str, ami_name: str, ami_id: str):
    parameter_name = get_parameter_name(yaml_file, ami_name)
    print(parameter_name)
    ami_id = get_ami_id(yaml_file, parameter_name)
    print(ami_id)

def main():
    service_catalog_factory_product_template_version_update(
        "../templates/iovpf/Portfolios/workload/Products/data-collection-middleware/Versions/v1/product.template.yaml",
        "data-collection-middleware", "ami-0123456789abcdef0")

if __name__ == "__main__":
    main()
