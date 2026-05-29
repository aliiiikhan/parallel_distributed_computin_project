"""
Distributed Task Scheduler - Main Server
Handles task distribution, worker management, and serves web dashboard
"""

import json
import time
import threading
import random
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse
import socketserver

# Global task and worker storage
tasks = {}
workers = {}
task_counter = 0
lock = threading.Lock()

class TaskScheduler:
    """Distributed Task Scheduler with Parallel Processing"""
    
    def __init__(self):
        self.task_queue = []
        self.completed_tasks = []
        
    def add_task(self, task_name, priority=5, complexity=10):
        """Add a new task to the distributed queue"""
        global task_counter
        with lock:
            task_counter += 1
            task_id = f"TASK-{task_counter:04d}"
            
            task = {
                'id': task_id,
                'name': task_name,
                'priority': priority,  # 1-10, lower is higher priority
                'complexity': complexity,  # Simulated processing time
                'status': 'PENDING',
                'assigned_worker': None,
                'created_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'started_at': None,
                'completed_at': None,
                'progress': 0,
                'result': None
            }
            
            tasks[task_id] = task
            self.task_queue.append(task_id)
            # Sort by priority
            self.task_queue.sort(key=lambda x: tasks[x]['priority'])
            
            print(f"[SCHEDULER] Task {task_id} added: {task_name}")
            return task_id
    
    def assign_task_to_worker(self, worker_id):
        """Assign pending task to available worker (Distributed Computing)"""
        with lock:
            if worker_id not in workers:
                workers[worker_id] = {
                    'id': worker_id,
                    'status': 'IDLE',
                    'current_task': None,
                    'tasks_completed': 0,
                    'registered_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
            
            worker = workers[worker_id]
            
            # Find pending task
            for task_id in self.task_queue:
                if tasks[task_id]['status'] == 'PENDING':
                    tasks[task_id]['status'] = 'RUNNING'
                    tasks[task_id]['assigned_worker'] = worker_id
                    tasks[task_id]['started_at'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                    worker['status'] = 'BUSY'
                    worker['current_task'] = task_id
                    
                    # Start parallel processing thread
                    thread = threading.Thread(
                        target=self._process_task_parallel,
                        args=(task_id, worker_id)
                    )
                    thread.daemon = True
                    thread.start()
                    
                    print(f"[DISTRIBUTED] Task {task_id} assigned to Worker {worker_id}")
                    return task_id
            
            worker['status'] = 'IDLE'
            return None
    
    def _process_task_parallel(self, task_id, worker_id):
        """Simulate parallel task processing"""
        task = tasks[task_id]
        complexity = task['complexity']
        
        # Simulate parallel processing steps
        for progress in range(0, 101, 10):
            time.sleep(complexity * 0.1)  # Simulated work
            with lock:
                tasks[task_id]['progress'] = progress
        
        # Task completed
        with lock:
            tasks[task_id]['status'] = 'COMPLETED'
            tasks[task_id]['progress'] = 100
            tasks[task_id]['completed_at'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            tasks[task_id]['result'] = f"Result of {task['name']}: {random.randint(1000, 9999)}"
            
            workers[worker_id]['status'] = 'IDLE'
            workers[worker_id]['current_task'] = None
            workers[worker_id]['tasks_completed'] += 1
            
            if task_id in self.task_queue:
                self.task_queue.remove(task_id)
            self.completed_tasks.append(task_id)
            
            print(f"[PARALLEL] Task {task_id} completed by Worker {worker_id}")


# Initialize scheduler
scheduler = TaskScheduler()


class DashboardHandler(BaseHTTPRequestHandler):
    """HTTP Handler for Web Dashboard and API"""
    
    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path
        
        if path == '/' or path == '/index.html':
            self._serve_file('dashboard/index.html', 'text/html')
        elif path == '/style.css':
            self._serve_file('dashboard/style.css', 'text/css')
        elif path == '/script.js':
            self._serve_file('dashboard/script.js', 'application/javascript')
        elif path == '/api/status':
            self._send_json(self._get_status())
        elif path == '/api/tasks':
            self._send_json(list(tasks.values()))
        elif path == '/api/workers':
            self._send_json(list(workers.values()))
        else:
            self._send_error(404, "Not Found")
    
    def do_POST(self):
        """Handle POST requests"""
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path
        
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length).decode('utf-8')
        params = urllib.parse.parse_qs(post_data)
        
        if path == '/api/add-task':
            task_name = params.get('name', ['Task'])[0]
            priority = int(params.get('priority', [5])[0])
            complexity = int(params.get('complexity', [10])[0])
            
            task_id = scheduler.add_task(task_name, priority, complexity)
            self._send_json({'success': True, 'task_id': task_id})
            
        elif path == '/api/register-worker':
            worker_id = params.get('worker_id', ['W1'])[0]
            task_id = scheduler.assign_task_to_worker(worker_id)
            self._send_json({
                'success': True, 
                'worker_id': worker_id,
                'assigned_task': task_id
            })
            
        else:
            self._send_error(404, "Not Found")
    
    def _serve_file(self, filepath, content_type):
        """Serve static files"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.end_headers()
            self.wfile.write(content.encode('utf-8'))
        except FileNotFoundError:
            self._send_error(404, "File Not Found")
    
    def _send_json(self, data):
        """Send JSON response"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))
    
    def _send_error(self, code, message):
        """Send error response"""
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({'error': message}).encode('utf-8'))
    
    def _get_status(self):
        """Get overall system status"""
        total = len(tasks)
        pending = sum(1 for t in tasks.values() if t['status'] == 'PENDING')
        running = sum(1 for t in tasks.values() if t['status'] == 'RUNNING')
        completed = sum(1 for t in tasks.values() if t['status'] == 'COMPLETED')
        
        return {
            'total_tasks': total,
            'pending': pending,
            'running': running,
            'completed': completed,
            'active_workers': sum(1 for w in workers.values() if w['status'] == 'BUSY'),
            'idle_workers': sum(1 for w in workers.values() if w['status'] == 'IDLE'),
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    
    def log_message(self, format, *args):
        """Suppress default logging"""
        pass


class ThreadedHTTPServer(socketserver.ThreadingMixIn, HTTPServer):
    """Handle requests in separate threads (Parallel Processing)"""
    allow_reuse_address = True
    daemon_threads = True


def auto_worker_simulator():
    """Automatically simulate workers joining the distributed system"""
    worker_names = ['Worker-Alpha', 'Worker-Beta', 'Worker-Gamma', 'Worker-Delta']
    
    while True:
        time.sleep(3)
        for worker_id in worker_names:
            if random.random() > 0.5:  # 50% chance to register
                scheduler.assign_task_to_worker(worker_id)


def main():
    """Main server startup"""
    print("=" * 60)
    print("  DISTRIBUTED TASK SCHEDULER WITH WEB DASHBOARD")
    print("  Parallel & Distributed Computing Project")
    print("=" * 60)
    print("\n🌐 Web Dashboard: http://localhost:8080")
    print("📊 API Endpoints:")
    print("   - GET  /api/status  - System status")
    print("   - GET  /api/tasks   - All tasks")
    print("   - GET  /api/workers - All workers")
    print("   - POST /api/add-task - Add new task")
    print("\nPress Ctrl+C to stop\n")
    
    # Start auto worker simulator in background
    simulator_thread = threading.Thread(target=auto_worker_simulator)
    simulator_thread.daemon = True
    simulator_thread.start()
    
    # Start HTTP server
    server = ThreadedHTTPServer(('0.0.0.0', 8080), DashboardHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n🛑 Server stopped.")
        server.shutdown()


if __name__ == '__main__':
    main()