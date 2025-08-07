import type { 
  FileItem, UploadResponse, ApiResponse, BulkOperation, 
  FolderCreate, FolderItem, BrowseResponse, SearchParams, PreviewResponse
} from './types';

// API base URL from environment variable or fallback to localhost
// For server-side (Docker), use backend service name
// For client-side (browser), use localhost
const getApiBaseUrl = () => {
    if (typeof window === 'undefined') {
        // Server-side: use Docker service name for internal communication
        return 'http://backend:8000/api';
    } else {
        // Client-side: use localhost for browser requests
        return import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';
    }
};

const getAuthBaseUrl = () => {
    if (typeof window === 'undefined') {
        // Server-side: use Docker service name for internal communication
        console.log('AUTH_BASE_URL (server-side): http://backend:8000/api/auth');
        return 'http://backend:8000/api/auth';
    } else {
        // Client-side: use localhost for browser requests
        const url = import.meta.env.VITE_AUTH_BASE_URL || 'http://localhost:8000/api/auth';
        console.log('AUTH_BASE_URL (client-side):', url);
        return url;
    }
};

const API_BASE_URL = getApiBaseUrl();
const AUTH_BASE_URL = getAuthBaseUrl();

class ApiClient {
    private authToken: string | null = null;

    constructor() {
        // Only access localStorage on the client side
        if (typeof window !== 'undefined') {
            this.authToken = localStorage.getItem('access_token');
        }
    }

    setAuthToken(token: string | null) {
        this.authToken = token;
        // Only access localStorage on the client side
        if (typeof window !== 'undefined') {
            if (token) {
                localStorage.setItem('access_token', token);
            } else {
                localStorage.removeItem('access_token');
            }
        }
    }

    private async request<T>(
        baseUrl: string,
        endpoint: string,
        options: RequestInit = {}
    ): Promise<T> {
        const url = `${baseUrl}${endpoint}`;
        console.log('API Request:', { url, method: options.method || 'GET', baseUrl, endpoint });
        
        const headers: Record<string, string> = {
            'Accept': 'application/json',
            ...(options.headers as Record<string, string> || {}),
        };

        if (this.authToken) {
            headers['Authorization'] = `Bearer ${this.authToken}`;
        }

        try {
            const response = await fetch(url, { ...options, headers });
            console.log('API Response:', { url, status: response.status, ok: response.ok });

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                console.error('API Error:', { url, status: response.status, errorData });
                throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
            }
            
            const contentType = response.headers.get('Content-Type');
            if (contentType?.includes('application/json')) {
                return await response.json();
            }
            
            // For non-json responses like file downloads
            return response as unknown as T;

        } catch (error) {
            console.error(`API request failed for ${endpoint}:`, error);
            throw error;
        }
    }

    private async apiRequest<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
        return this.request<T>(API_BASE_URL, endpoint, options);
    }

    private async authApiRequest<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
        return this.request<T>(AUTH_BASE_URL, endpoint, options);
    }

    // Auth
    async register(username: string, email: string, password: string): Promise<any> {
        return this.authApiRequest('/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, email, password }),
        });
    }

    async login(username: string, password: string): Promise<{ access_token: string }> {
        const response = await this.authApiRequest<{ access_token: string }>('/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password }),
        });
        this.setAuthToken(response.access_token);
        return response;
    }

    async checkUsers(): Promise<{ users_exist: boolean; user_count: number }> {
        return this.authApiRequest('/check-users');
    }

    async logout(): Promise<void> {
        this.setAuthToken(null);
    }

    async get(endpoint: string): Promise<any> {
        return this.apiRequest(endpoint);
    }
    
    async post(endpoint: string, data: any): Promise<any> {
        return this.apiRequest(endpoint, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data),
        });
    }
    
    async authPost(endpoint: string, data: any): Promise<any> {
        return this.authApiRequest(endpoint, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data),
        });
    }
    
    // Files
    async uploadFile(file: File, path: string): Promise<UploadResponse> {
        const formData = new FormData();
        formData.append('file', file);
        const endpoint = `/files/upload?path=${encodeURIComponent(path)}`;
        return this.apiRequest(endpoint, {
            method: 'POST',
            body: formData,
        });
    }

    async downloadFile(fileId: string): Promise<Response> {
        const endpoint = `/files/${fileId}/download`;
        try {
            console.log('Downloading file with ID:', fileId);
            console.log('Download endpoint:', endpoint);
            
            // Use direct API request - backend now streams the file directly
            const response = await this.request<Response>(API_BASE_URL, endpoint, {
                method: 'GET',
            });
            
            console.log('Download response status:', response.status);
            console.log('Download response ok:', response.ok);
            
            return response;
        } catch (error) {
            console.error('Download API error:', error);
            throw new Error(`Failed to download file: ${error instanceof Error ? error.message : 'Unknown error'}`);
        }
    }

    async deleteFile(fileId: string): Promise<any> {
        const endpoint = `/files/${fileId}`;
        return this.apiRequest(endpoint, {
            method: 'DELETE',
        });
    }

    async renameFile(fileId: string, newName: string): Promise<any> {
        const endpoint = `/files/${fileId}/rename`;
        return this.apiRequest(endpoint, {
            method: 'PUT',
            body: JSON.stringify({ new_name: newName }),
            headers: {
                'Content-Type': 'application/json',
            },
        });
    }

    async moveFile(fileId: string, targetPath: string): Promise<any> {
        const endpoint = `/files/${fileId}/move`;
        return this.apiRequest(endpoint, {
            method: 'PUT',
            body: JSON.stringify({ target_path: targetPath }),
            headers: {
                'Content-Type': 'application/json',
            },
        });
    }

    async getFilePreview(fileId: string): Promise<PreviewResponse> {
        const endpoint = `/files/${fileId}/preview`;
        return this.apiRequest(endpoint);
    }

    // Folders
    async createFolder(folderData: FolderCreate): Promise<any> {
        return this.apiRequest('/folders', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(folderData),
        });
    }

    async deleteFolder(folderId: string): Promise<any> {
        return this.apiRequest(`/folders/${folderId}`, {
            method: 'DELETE',
        });
    }

    async updateFolder(folderId: string, folderData: { name: string }): Promise<any> {
        return this.apiRequest(`/folders/${folderId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(folderData),
        });
    }

    // Browse
    async browse(path: string = '/'): Promise<BrowseResponse> {
        console.log('API Client: Starting browse request for path:', path);
        try {
            // Add cache-busting parameter to ensure fresh data
            const timestamp = Date.now();
            const result = await this.apiRequest<BrowseResponse>(`/browse?path=${encodeURIComponent(path)}&_t=${timestamp}`);
            console.log('API Client: Browse request successful:', result);
            return result;
        } catch (error) {
            console.error('API Client: Browse request failed:', error);
            throw error;
        }
    }

    // Stats
    async getStorageStats(): Promise<any> {
        return this.apiRequest('/storage/stats');
    }
}

export const apiClient = new ApiClient();
