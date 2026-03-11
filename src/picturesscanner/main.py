from picturesscanner.discovery import scan_network


def main():
    print("Welcome to Pictures Scanner!")
    print("Scanning your local network for printers and scanners...")
    print("-" * 40)
    
    # Scanning for 5 seconds to ensure we find devices
    devices = scan_network(duration=5)
    
    if not devices:
        print("No devices found on the local network.")
    else:
        print(f"Discovered {len(devices)} device(s):")
        for i, device in enumerate(devices, 1):
            print(f"\n{i}. Device: {device.name}")
            print(f"   Server: {device.server}")
            print(f"   Addresses: {', '.join(device.address)}")
            print(f"   Type: {device.type}")
            if device.properties:
                print("   Properties:")
                for key, value in device.properties.items():
                    print(f"     - {key}: {value}")
    
    print("-" * 40)
    print("Scan complete.")


if __name__ == "__main__":
    main()
