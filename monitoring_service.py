"""
Windows Service Wrapper for Comprehensive Monitoring Agent
Runs as a background service, starts automatically with Windows

LEGAL NOTICE: This software is for authorized employee monitoring only.
Ensure compliance with local labor laws and company policies.
Employees must be notified of monitoring in accordance with regulations.
"""

import os
import sys
import time
import socket
import json
import logging
from pathlib import Path

# Service-specific imports
try:
    import win32serviceutil
    import win32service
    import win32event
    import servicemanager
except ImportError:
    print("ERROR: pywin32 required for Windows services")
    print("Install with: pip install pywin32")
    sys.exit(1)

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import the comprehensive agent
try:
    from comprehensive_agent import ComprehensiveAgent
except ImportError:
    print("ERROR: comprehensive_agent.py must be in the same directory")
    sys.exit(1)


# ═══════════════════════════════════════════════════════════════════════
# Configuration
# ═══════════════════════════════════════════════════════════════════════

class ServiceConfig:
    """Service configuration - edit these values"""
    
    # Service Details
    SERVICE_NAME = "InsiderThreatMonitor"
    SERVICE_DISPLAY_NAME = "Insider Threat Detection Monitor"
    SERVICE_DESCRIPTION = "Monitors system activity for insider threat detection and data loss prevention"
    
    # Default monitoring server (can be overridden in config file)
    DEFAULT_SERVER = "http://192.168.1.100:5050"
    
    # Reporting interval in seconds
    REPORT_INTERVAL = 15
    
    # Config file location
    CONFIG_FILE = os.path.join(os.environ.get('ProgramData', 'C:\\ProgramData'), 
                               'InsiderThreatMonitor', 'config.json')
    
    # Log file location
    LOG_DIR = os.path.join(os.environ.get('ProgramData', 'C:\\ProgramData'), 
                           'InsiderThreatMonitor', 'logs')
    LOG_FILE = os.path.join(LOG_DIR, 'service.log')


# ═══════════════════════════════════════════════════════════════════════
# Network Auto-Discovery
# ═══════════════════════════════════════════════════════════════════════

class ServerDiscovery:
    """Automatically discover monitoring server on the network"""
    
    @staticmethod
    def find_server_by_hostname(hostname="MONITORING-SERVER"):
        """Try to find server by hostname"""
        try:
            ip = socket.gethostbyname(hostname)
            return f"http://{ip}:5050"
        except socket.gaierror:
            return None
    
    @staticmethod
    def find_server_by_network_scan(port=5050):
        """Scan local network for monitoring server"""
        try:
            # Get local IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            
            # Get network prefix (e.g., 192.168.1)
            network_prefix = '.'.join(local_ip.split('.')[:-1])
            
            # Try common server IPs first
            common_hosts = [1, 100, 101, 254]
            
            for host in common_hosts:
                test_ip = f"{network_prefix}.{host}"
                if test_ip == local_ip:
                    continue
                    
                try:
                    # Quick connection test
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(0.5)
                    result = sock.connect_ex((test_ip, port))
                    sock.close()
                    
                    if result == 0:
                        return f"http://{test_ip}:{port}"
                except:
                    pass
            
        except Exception as e:
            logging.error(f"Server discovery failed: {e}")
        
        return None
    
    @staticmethod
    def discover_server():
        """Try multiple methods to discover the monitoring server"""
        logging.info("Attempting to discover monitoring server...")
        
        # Method 1: Try hostname
        server = ServerDiscovery.find_server_by_hostname("MONITORING-SERVER")
        if server:
            logging.info(f"Found server by hostname: {server}")
            return server
        
        # Method 2: Network scan
        server = ServerDiscovery.find_server_by_network_scan()
        if server:
            logging.info(f"Found server by network scan: {server}")
            return server
        
        logging.warning("Could not auto-discover server, using default configuration")
        return None


# ═══════════════════════════════════════════════════════════════════════
# Windows Service Implementation
# ═══════════════════════════════════════════════════════════════════════

class MonitoringService(win32serviceutil.ServiceFramework):
    """Windows Service for Insider Threat Monitoring"""
    
    _svc_name_ = ServiceConfig.SERVICE_NAME
    _svc_display_name_ = ServiceConfig.SERVICE_DISPLAY_NAME
    _svc_description_ = ServiceConfig.SERVICE_DESCRIPTION
    
    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self.running = False
        
        # Setup logging
        self._setup_logging()
        
        # Load or create configuration
        self.config = self._load_config()
        
        # Monitoring agent instance
        self.agent = None
    
    def _setup_logging(self):
        """Configure logging to file"""
        try:
            os.makedirs(ServiceConfig.LOG_DIR, exist_ok=True)
            
            logging.basicConfig(
                level=logging.INFO,
                format='%(asctime)s - %(levelname)s - %(message)s',
                handlers=[
                    logging.FileHandler(ServiceConfig.LOG_FILE),
                    logging.StreamHandler()
                ]
            )
        except Exception as e:
            # Fallback to event log
            servicemanager.LogErrorMsg(f"Failed to setup file logging: {e}")
    
    def _load_config(self):
        """Load or create service configuration"""
        try:
            if os.path.exists(ServiceConfig.CONFIG_FILE):
                with open(ServiceConfig.CONFIG_FILE, 'r') as f:
                    config = json.load(f)
                    logging.info(f"Loaded configuration from {ServiceConfig.CONFIG_FILE}")
                    return config
        except Exception as e:
            logging.warning(f"Could not load config file: {e}")
        
        # Create default config
        config = {
            "server_url": ServiceConfig.DEFAULT_SERVER,
            "report_interval": ServiceConfig.REPORT_INTERVAL,
            "auto_discover": True,
        }
        
        self._save_config(config)
        return config
    
    def _save_config(self, config):
        """Save configuration to file"""
        try:
            os.makedirs(os.path.dirname(ServiceConfig.CONFIG_FILE), exist_ok=True)
            with open(ServiceConfig.CONFIG_FILE, 'w') as f:
                json.dump(config, f, indent=2)
            logging.info(f"Saved configuration to {ServiceConfig.CONFIG_FILE}")
        except Exception as e:
            logging.error(f"Could not save config: {e}")
    
    def SvcStop(self):
        """Called when service is stopped"""
        logging.info("Service stop requested")
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        win32event.SetEvent(self.stop_event)
        self.running = False
        
        # Stop monitoring agent
        if self.agent:
            try:
                self.agent.stop()
            except:
                pass
    
    def SvcDoRun(self):
        """Called when service starts"""
        logging.info("=" * 70)
        logging.info("Insider Threat Detection Service Starting")
        logging.info("=" * 70)
        
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, '')
        )
        
        self.running = True
        self.main()
    
    def main(self):
        """Main service loop"""
        retry_count = 0
        max_retries = 5
        
        while self.running:
            try:
                # Auto-discover server if enabled
                server_url = self.config.get('server_url')
                
                if self.config.get('auto_discover', True):
                    discovered = ServerDiscovery.discover_server()
                    if discovered:
                        server_url = discovered
                        # Update config with discovered server
                        self.config['server_url'] = server_url
                        self._save_config(self.config)
                
                if not server_url:
                    server_url = ServiceConfig.DEFAULT_SERVER
                    logging.warning(f"Using default server: {server_url}")
                
                logging.info(f"Starting monitoring agent...")
                logging.info(f"Server: {server_url}")
                logging.info(f"Interval: {self.config.get('report_interval', 15)}s")
                
                # Create and start monitoring agent
                self.agent = ComprehensiveAgent(
                    server_url=server_url,
                    interval=self.config.get('report_interval', 15)
                )
                
                # Run agent (blocks until stopped)
                self.agent.start()
                
                # If we get here, agent stopped (shouldn't happen unless service stops)
                logging.info("Agent stopped")
                retry_count = 0
                
            except Exception as e:
                retry_count += 1
                logging.error(f"Service error (attempt {retry_count}/{max_retries}): {e}")
                
                if retry_count >= max_retries:
                    logging.critical("Max retries reached, stopping service")
                    self.SvcStop()
                    break
                
                # Wait before retry
                wait_time = min(60, 10 * retry_count)
                logging.info(f"Retrying in {wait_time} seconds...")
                
                # Wait with check for stop event
                if win32event.WaitForSingleObject(self.stop_event, wait_time * 1000) == win32event.WAIT_OBJECT_0:
                    break
        
        logging.info("Service stopped")
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STOPPED,
            (self._svc_name_, '')
        )


# ═══════════════════════════════════════════════════════════════════════
# Service Management Functions
# ═══════════════════════════════════════════════════════════════════════

def install_service():
    """Install the Windows service"""
    print("\n" + "=" * 70)
    print("INSTALLING INSIDER THREAT DETECTION SERVICE")
    print("=" * 70)
    
    try:
        # Install service
        win32serviceutil.InstallService(
            MonitoringService._svc_class_,
            MonitoringService._svc_name_,
            MonitoringService._svc_display_name_,
            description=MonitoringService._svc_description_,
            startType=win32service.SERVICE_AUTO_START
        )
        
        print(f"\n✅ Service '{ServiceConfig.SERVICE_DISPLAY_NAME}' installed successfully!")
        print(f"\nService Details:")
        print(f"  Name: {ServiceConfig.SERVICE_NAME}")
        print(f"  Start Type: Automatic (starts with Windows)")
        print(f"  Config File: {ServiceConfig.CONFIG_FILE}")
        print(f"  Log File: {ServiceConfig.LOG_FILE}")
        
        print(f"\nTo start the service now, run:")
        print(f"  net start {ServiceConfig.SERVICE_NAME}")
        print(f"\nOr use Services.msc to manage it")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Installation failed: {e}")
        print(f"\nMake sure you're running as Administrator!")
        return False


def start_service():
    """Start the service"""
    try:
        win32serviceutil.StartService(ServiceConfig.SERVICE_NAME)
        print(f"✅ Service started: {ServiceConfig.SERVICE_DISPLAY_NAME}")
        return True
    except Exception as e:
        print(f"❌ Failed to start service: {e}")
        return False


def stop_service():
    """Stop the service"""
    try:
        win32serviceutil.StopService(ServiceConfig.SERVICE_NAME)
        print(f"✅ Service stopped: {ServiceConfig.SERVICE_DISPLAY_NAME}")
        return True
    except Exception as e:
        print(f"❌ Failed to stop service: {e}")
        return False


def remove_service():
    """Uninstall the service"""
    try:
        # Stop first
        try:
            win32serviceutil.StopService(ServiceConfig.SERVICE_NAME)
            time.sleep(2)
        except:
            pass
        
        # Remove service
        win32serviceutil.RemoveService(ServiceConfig.SERVICE_NAME)
        print(f"✅ Service removed: {ServiceConfig.SERVICE_DISPLAY_NAME}")
        return True
        
    except Exception as e:
        print(f"❌ Failed to remove service: {e}")
        return False


def service_status():
    """Check service status"""
    try:
        status = win32serviceutil.QueryServiceStatus(ServiceConfig.SERVICE_NAME)
        state = status[1]
        
        state_map = {
            win32service.SERVICE_STOPPED: "STOPPED",
            win32service.SERVICE_START_PENDING: "STARTING",
            win32service.SERVICE_STOP_PENDING: "STOPPING",
            win32service.SERVICE_RUNNING: "RUNNING",
            win32service.SERVICE_CONTINUE_PENDING: "CONTINUING",
            win32service.SERVICE_PAUSE_PENDING: "PAUSING",
            win32service.SERVICE_PAUSED: "PAUSED",
        }
        
        print(f"\nService Status: {state_map.get(state, 'UNKNOWN')}")
        return state
        
    except Exception as e:
        print(f"❌ Could not query service status: {e}")
        return None


# ═══════════════════════════════════════════════════════════════════════
# Main Entry Point
# ═══════════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    if len(sys.argv) == 1:
        # No arguments - try to start as service
        try:
            servicemanager.Initialize()
            servicemanager.PrepareToHostSingle(MonitoringService)
            servicemanager.StartServiceCtrlDispatcher()
        except Exception as e:
            print(f"\nThis script must be run with arguments or installed as a service.")
            print(f"\nUsage:")
            print(f"  python monitoring_service.py install   - Install service")
            print(f"  python monitoring_service.py start     - Start service")
            print(f"  python monitoring_service.py stop      - Stop service")
            print(f"  python monitoring_service.py remove    - Uninstall service")
            print(f"  python monitoring_service.py status    - Check service status")
    else:
        # Handle command line arguments
        win32serviceutil.HandleCommandLine(MonitoringService)
