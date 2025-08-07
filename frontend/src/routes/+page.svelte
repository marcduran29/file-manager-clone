<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { apiClient } from '$lib/api';
	import LoadingSpinner from '$lib/components/LoadingSpinner.svelte';

	onMount(async () => {
		const token = localStorage.getItem('access_token');
		if (token) {
			try {
				apiClient.setAuthToken(token);
				await apiClient.get('/auth/me');
				goto('/dashboard', { replaceState: true });
			} catch (error) {
				localStorage.removeItem('access_token');
				apiClient.setAuthToken(null);
				goto('/login', { replaceState: true });
			}
		} else {
			goto('/login', { replaceState: true });
		}
	});
</script>

<LoadingSpinner />
