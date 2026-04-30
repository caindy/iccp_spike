import sys
import os
import yaml
import json

# Ensure FreeTase2 is in the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'FreeTase2'))
import tase2.client.client as tase2client
from pyiec61850 import pyiec61850 as iec61850

class IccpClient:
    def __init__(self):
        self.connected = False
        self.default_conf_file = "client_conf.yml"
        self.default_data_conf = "data_conf.json"
        self._write_default_configs()

    def _write_default_configs(self):
        # Default connection config
        if not os.path.exists(self.default_conf_file):
            conf = {
                "transport_parameters": {
                    "remote_server": "127.0.0.1",
                    "remote_port": 102,
                    "keepalive": 5,
                    "tls": False
                },
                "iso_parameters": {
                    "use_defaults": True,
                    "local_ap_title": "1.2.32.2",
                    "local_ae_qual": 1,
                    "local_tselector": [0, 1],
                    "local_sselector": [0, 1],
                    "local_pselector": [0, 0, 0, 1],
                    "remote_ap_title": "1.2.3",
                    "remote_ae_qual": 21,
                    "remote_tselector": [0, 1],
                    "remote_sselector": [0, 1],
                    "remote_pselector": [0, 0, 0, 1]
                },
                "tase2_parameters": {
                    "blt_id": "TestBilTab",
                    "blt_version": "1",
                    "tase2_version": "2000-8",
                    "domain": "TestDomain",
                    "assoc_id": "TestAssoc",
                    "ae_title": "1.2.32.2-1",
                    "supported_features": "1.2"
                }
            }
            with open(self.default_conf_file, "w") as f:
                yaml.dump(conf, f)

        # Default data config
        if not os.path.exists(self.default_data_conf):
            data_conf = {
                "datasets": [
                    {
                        "ds_name": "ds_real",
                        "ds_type": "analog",
                        "ds_values": [
                            {"id": "tm1", "type": "real"},
                            {"id": "tm2", "type": "real"}
                        ]
                    }
                ]
            }
            with open(self.default_data_conf, "w") as f:
                json.dump(data_conf, f)

    def connect(self, ip, port, domain):
        try:
            # Update conf file with new IP/Port
            with open(self.default_conf_file, "r") as f:
                conf = yaml.safe_load(f)
            
            conf["transport_parameters"]["remote_server"] = ip
            conf["transport_parameters"]["remote_port"] = int(port)
            conf["tase2_parameters"]["domain"] = domain
            
            with open(self.default_conf_file, "w") as f:
                yaml.dump(conf, f)

            # Init ICCP
            if not tase2client.init_iccp(self.default_conf_file):
                return False, "Failed to initialize ICCP client."
            
            if not tase2client.connect_iccp():
                return False, "Failed to connect to ICCP server."
            
            self.connected = True
            return True, "Connected successfully."
        except Exception as e:
            return False, f"Exception during connection: {str(e)}"

    def disconnect(self):
        if self.connected and tase2client.conn:
            try:
                mmsError = iec61850.toMmsErrorP()
                iec61850.MmsConnection_conclude(tase2client.conn.MmsConnection, mmsError)
            except Exception as e:
                pass
        self.connected = False
        return True, "Disconnected."

    def read_value(self, item_id):
        if not self.connected:
            return False, "Not connected to server."
        
        try:
            mmsError = iec61850.toMmsErrorP()
            domain = tase2client.vcc.domain
            
            value = iec61850.MmsConnection_readVariable(
                tase2client.conn.MmsConnection, 
                mmsError, 
                domain, 
                item_id
            )
            
            if not value:
                return False, f"Failed to read item {item_id}. Item may not exist or access denied."
            
            val_part1 = iec61850.MmsValue_toDouble(iec61850.MmsValue_getElement(value, 0))
            return True, str(val_part1)
        except Exception as e:
            return False, f"Exception while reading: {str(e)}"
