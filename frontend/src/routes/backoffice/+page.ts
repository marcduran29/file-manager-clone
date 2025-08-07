import { redirect } from '@sveltejs/kit';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch }) => {
	// Check if user is authenticated
	if (typeof window !== 'undefined') {
		const token = localStorage.getItem('access_token');
		if (!token) {
			throw redirect(302, '/login');
		}
	}
	
	return {};
};
