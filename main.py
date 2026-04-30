import sys
import pyiec61850.pyiec61850 as raw_iec61850
# Map the missing SWIG helper function used by FreeTase2
if not hasattr(raw_iec61850, "toMmsErrorP"):
    raw_iec61850.toMmsErrorP = raw_iec61850.MmsError_create
sys.modules['iec61850'] = raw_iec61850

from nicegui import ui, run
import asyncio
from iccp_client import IccpClient

client = IccpClient()

# State
log_messages = []

def log(msg):
    log_messages.insert(0, msg)
    if len(log_messages) > 50:
        log_messages.pop()
    log_view.refresh()

@ui.refreshable
def log_view():
    for msg in log_messages:
        ui.label(msg).classes("text-sm font-mono text-gray-300 break-all")

async def handle_connect():
    ip = ip_input.value
    port = port_input.value
    domain = domain_input.value
    
    if not ip or not port or not domain:
        ui.notify("Please fill in all connection details.", type="warning")
        return
        
    log(f"Attempting to connect to {ip}:{port} (Domain: {domain})...")
    ui.notify("Connecting...")
    
    success, msg = await run.io_bound(client.connect, ip, port, domain)
    if success:
        log(f"✅ {msg}")
        ui.notify(msg, type="positive")
        update_ui_state()
    else:
        log(f"❌ {msg}")
        ui.notify("Connection failed", type="negative")

async def handle_disconnect():
    log("Disconnecting...")
    success, msg = await run.io_bound(client.disconnect)
    if success:
        log(f"✅ {msg}")
        ui.notify(msg, type="info")
        update_ui_state()

async def handle_read():
    item_id = item_input.value
    if not item_id:
        ui.notify("Please enter an Item ID.", type="warning")
        return
        
    log(f"Reading item: {item_id}...")
    success, value = await run.io_bound(client.read_value, item_id)
    
    if success:
        log(f"✅ Read {item_id}: {value}")
        read_result.set_text(value)
        ui.notify(f"Value: {value}", type="positive")
    else:
        log(f"❌ Read failed for {item_id}: {value}")
        read_result.set_text("Error")
        ui.notify("Read failed", type="negative")

def update_ui_state():
    is_connected = client.connected
    
    # Update status indicator
    status_indicator.classes(replace="w-3 h-3 rounded-full " + ("bg-green-500" if is_connected else "bg-red-500"))
    status_text.set_text("Connected" if is_connected else "Disconnected")
    
    # Toggle buttons
    connect_btn.disable() if is_connected else connect_btn.enable()
    disconnect_btn.enable() if is_connected else disconnect_btn.disable()
    
    # Enable operations
    item_input.enable() if is_connected else item_input.disable()
    read_btn.enable() if is_connected else read_btn.disable()

# ==========================================
# UI Layout
# ==========================================

ui.colors(primary='#1976D2', secondary='#26A69A', accent='#9C27B0', positive='#21BA45', negative='#C10015', info='#31CCEC', warning='#F2C037')
ui.query('body').style('background-color: #121212; color: #ffffff;')

with ui.header().classes('bg-slate-900 shadow-lg flex items-center justify-between px-6 py-3'):
    ui.label('ICCP-TASE.2 Client').classes('text-2xl font-bold tracking-wider text-blue-400')
    
    with ui.row().classes('items-center gap-2'):
        status_indicator = ui.element('div').classes('w-3 h-3 rounded-full bg-red-500 shadow-[0_0_8px_rgba(239,68,68,0.8)]')
        status_text = ui.label('Disconnected').classes('text-sm font-semibold uppercase tracking-wide text-gray-300')

with ui.column().classes('w-full max-w-5xl mx-auto p-6 gap-6'):
    
    # Connection Card
    with ui.card().classes('w-full bg-slate-800 border border-slate-700 shadow-xl rounded-xl p-6'):
        ui.label('Connection Settings').classes('text-xl font-semibold mb-4 text-gray-100')
        with ui.row().classes('w-full gap-4 items-end'):
            ip_input = ui.input('Server IP', value='127.0.0.1').classes('flex-1')
            ip_input.props('outlined dark color="blue-400"')
            
            port_input = ui.input('Port', value='102').classes('w-32')
            port_input.props('outlined dark color="blue-400"')
            
            domain_input = ui.input('Domain', value='TestDomain').classes('w-48')
            domain_input.props('outlined dark color="blue-400"')
            
            connect_btn = ui.button('Connect', on_click=handle_connect).classes('bg-blue-600 hover:bg-blue-500 text-white px-6 py-2 rounded shadow-md transition-colors')
            disconnect_btn = ui.button('Disconnect', on_click=handle_disconnect).classes('bg-red-600 hover:bg-red-500 text-white px-6 py-2 rounded shadow-md transition-colors')
            disconnect_btn.disable()

    # Operations Card
    with ui.card().classes('w-full bg-slate-800 border border-slate-700 shadow-xl rounded-xl p-6'):
        ui.label('Data Operations').classes('text-xl font-semibold mb-4 text-gray-100')
        with ui.row().classes('w-full gap-6 items-end'):
            with ui.column().classes('flex-1 gap-2'):
                item_input = ui.input('Item ID to Read', value='tm1').classes('w-full')
                item_input.props('outlined dark color="blue-400"')
                item_input.disable()
            
            read_btn = ui.button('Read Value', on_click=handle_read).classes('bg-emerald-600 hover:bg-emerald-500 text-white px-6 py-2 rounded shadow-md transition-colors h-14')
            read_btn.disable()
            
            with ui.column().classes('w-64 bg-slate-900 border border-slate-700 rounded p-3 h-14 justify-center'):
                ui.label('Result:').classes('text-xs text-gray-400')
                read_result = ui.label('--').classes('text-lg font-bold text-emerald-400 font-mono')

    # Logs Card
    with ui.card().classes('w-full bg-slate-800 border border-slate-700 shadow-xl rounded-xl p-0 overflow-hidden flex-1 min-h-[300px]'):
        with ui.row().classes('w-full bg-slate-900 p-3 border-b border-slate-700'):
            ui.label('Event Log').classes('font-semibold text-gray-300')
        
        with ui.scroll_area().classes('w-full h-64 p-4 bg-[#0a0a0a]'):
            log_view()

ui.run(title='ICCP Client', favicon='⚡', port=8080, reload=False)
