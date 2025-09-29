import json
import os
from binascii import unhexlify

def reassemble_bittorrent_file(json_file_path, output_filename="reconstructed_file.bin"):
    """
    Reassembles a file from BitTorrent piece data extracted via tshark.

    Args:
        json_file_path (str): Path to the JSON file containing tshark output.
        output_filename (str): Name for the reconstructed output file.
    """
    pieces = {}
    
    # 1. Load and Parse the JSON Data
    try:
        with open(json_file_path, 'r') as f:
            packet_data = json.load(f)
    except FileNotFoundError:
        print(f"Error: JSON file not found at {json_file_path}")
        return
    except json.JSONDecodeError:
        print(f"Error: Could not decode JSON from {json_file_path}. Ensure it's valid JSON array.")
        return

    print(f"Found {len(packet_data)} packets containing BitTorrent piece data.")
    error_count = 0

    # 2. Extract and Store Pieces by Index and Offset
    for packet in packet_data:
        try:
            # Navigate the nested JSON structure
            layers = packet['_source']['layers']
            bittorrent_msg = layers['bittorrent']['bittorrent.msg']
            
            # Extract key metadata
            
            # --- FIX APPLIED HERE: Use base=16 for hex strings ---
            # TShark's JSON output for numeric fields can sometimes include the '0x' prefix.
            # We explicitly tell int() to parse the string as base 16 (hexadecimal).
            index_str = bittorrent_msg['bittorrent.piece.index']
            begin_str = bittorrent_msg['bittorrent.piece.begin']
            
            index = int(index_str, 16)
            begin = int(begin_str, 16)
            # ----------------------------------------------------
            
            # The raw data is in the bittorrent.piece.data field.
            # TShark's default hex output uses colons, so we clean it up.
            hex_data = bittorrent_msg['bittorrent.piece.data'].replace(':', '')
            
            # Convert hex string to raw bytes
            data = unhexlify(hex_data)
            
            # Use a tuple (index, begin) as a unique key for each piece/block
            pieces[(index, begin)] = data
            
        except KeyError as e:
            # Skip packets that might be missing necessary fields
            # (e.g., if the display filter was slightly too broad)
            continue
        except ValueError:
            # Handle cases where the string isn't a valid hex value (e.g., if the field is empty or malformed)
            error_count += 1
            continue
        except Exception as e:
            # General error during processing
            error_count += 1
            # print(f"An error occurred while processing a packet: {e}") 
            continue

    if error_count > 0:
        print(f"Warning: Skipped {error_count} packets due to errors or missing fields.")
    
    # 3. Sort Pieces and Calculate File Size
    if not pieces:
        print("No valid BitTorrent piece data was successfully extracted. Cannot reassemble.")
        return

    # Sort the blocks based on piece index, then offset within the piece
    sorted_pieces = sorted(pieces.items())
    
    # 4. Write the Reassembled Data to the Output File (Binary Mode)
    total_written_bytes = 0
    with open(output_filename, 'wb') as outfile:
        # Write the sorted pieces contiguously
        for (index, begin), data in sorted_pieces:
            outfile.write(data)
            total_written_bytes += len(data)

    print("-" * 50)
    print(f"Reassembly complete!")
    print(f"Output file: {output_filename}")
    print(f"Total size written: {total_written_bytes:,} bytes")
    print(f"Note: Missing pieces in the capture file will result in a corrupted output.")


if __name__ == "__main__":
    json_input_file = "bittorrent_pieces.json"
    output_file_name = "downloaded_file.bin" 
    
    reassemble_bittorrent_file(json_input_file, output_file_name)
