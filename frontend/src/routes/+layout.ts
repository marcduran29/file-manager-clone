import { browser } from '$app/environment';
import { apiClient } from '$lib/api';
import type { LayoutLoad } from './$types';

export const load: LayoutLoad = async () => {
	// Only try to authenticate on the client side, and don't block the page load
	if (browser) {
		try {
			const token = localStorage.getItem('access_token');
			if (token) {
				apiClient.setAuthToken(token);
				const user = await apiClient.get('/auth/me');
				return {
					session: { user: user.data }
				};
			}
		} catch (error) {
			// Clear invalid token
			localStorage.removeItem('access_token');
			apiClient.setAuthToken(null);
		}
	}

	return {
		session: { user: null }
	};
};
