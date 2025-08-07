export interface FileItem {
  id: string;
  filename?: string;  // For files
  name?: string;      // For folders and unified view
  size?: number;      // Files only
  content_type?: string;  // Files only
  upload_date?: string;   // Files only
  created_date?: string;  // Folders only
  path: string;
  full_path?: string; // Folders only
  is_folder?: boolean;
  type?: 'file' | 'folder';  // For unified browse view
}

export interface UploadResponse {
  id: string;
  filename: string;
  size: number;
  upload_date: string;
  path: string;
}

export interface ApiResponse<T = any> {
  data?: T;
  message?: string;
  error?: string;
}

export interface BulkOperation {
  file_ids: string[];
  operation: 'delete' | 'move';
  target_path?: string;
}

export interface FolderCreate {
  name: string;
  path: string;
}

export interface FolderItem {
  id: string;
  name: string;
  path: string;
  full_path: string;
  created_date: string;
  is_folder: boolean;
}

export interface BrowseResponse {
  path: string;
  folders: Array<{
    id: string;
    name: string;
    type: 'folder';
    path: string;
    full_path: string;
    created_date: string;
    is_folder: true;
  }>;
  files: Array<{
    id: string;
    name: string;
    type: 'file';
    size: number;
    content_type: string;
    upload_date: string;
    path: string;
    is_folder: false;
  }>;
  total_folders: number;
  total_files: number;
}

export interface SearchParams {
  query?: string;
  path?: string;
  file_type?: string;
  sort_by?: 'name' | 'date' | 'size';
  sort_order?: 'asc' | 'desc';
  skip?: number;
  limit?: number;
}

export interface PreviewResponse {
  preview_url: string;
  content_type: string;
  filename: string;
  size: number;
  is_previewable: boolean;
}
