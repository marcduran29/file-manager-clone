export function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 Bytes';
  
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

export function formatFileSizeForDashboard(bytes: number): string {
  if (bytes === 0) return '0 Bytes';
  
  const k = 1024;
  const mb = bytes / Math.pow(k, 2); // Convert to MB
  
  if (mb < 1) {
    const kb = bytes / k;
    if (kb < 1) {
      return bytes + ' Bytes';
    }
    return parseFloat(kb.toFixed(1)) + ' KB';
  }
  
  // Always show in MB for dashboard, with 1 decimal place
  return parseFloat(mb.toFixed(1)) + ' MB';
}

export function formatDate(dateString: string): string {
  const date = new Date(dateString);
  return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
}

export function getFileIcon(contentType: string): string {
  if (contentType.startsWith('image/')) return '🖼️';
  if (contentType.startsWith('video/')) return '🎥';
  if (contentType.startsWith('audio/')) return '🎵';
  if (contentType.includes('pdf')) return '📄';
  if (contentType.includes('text/')) return '📝';
  if (contentType.includes('zip') || contentType.includes('archive')) return '📦';
  return '📁';
}

export function validateFileName(filename: string): { valid: boolean; error?: string } {
  if (!filename || filename.trim().length === 0) {
    return { valid: false, error: 'Filename cannot be empty' };
  }
  
  if (filename.length > 255) {
    return { valid: false, error: 'Filename too long (max 255 characters)' };
  }
  
  const invalidChars = /[<>:"/\\|?*]/;
  if (invalidChars.test(filename)) {
    return { valid: false, error: 'Filename contains invalid characters' };
  }
  
  return { valid: true };
}
