<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { apiClient } from '$lib/api';
	import LoadingSpinner from './LoadingSpinner.svelte';

	const dispatch = createEventDispatcher();

	// Login state
	let username = '';
	let password = '';
	let loading = false;
	let error = '';

	// Modal state
	let showRegisterModal = false;
	let registerUsername = '';
	let registerPassword = '';
	let registerLoading = false;
	let registerError = '';
	let registerSuccess = '';

	// Validation
	let registerUsernameError = '';
	let registerPasswordError = '';

	async function handleLogin() {
		if (!username || !password) {
			error = 'Please enter both username and password';
			return;
		}

		try {
			loading = true;
			error = '';

			const response = await apiClient.login(username, password);

			// Store the token
			apiClient.setAuthToken(response.access_token);
			
			// Dispatch success event
			dispatch('login-success');
		} catch (err: any) {
			console.error('Login failed:', err);
			error = err.message || 'Login failed. Please check your credentials.';
		} finally {
			loading = false;
		}
	}

	function handleKeyPress(event: KeyboardEvent) {
		if (event.key === 'Enter') {
			handleLogin();
		}
	}

	function openRegisterModal() {
		showRegisterModal = true;
		registerUsername = '';
		registerPassword = '';
		registerError = '';
		registerSuccess = '';
		registerUsernameError = '';
		registerPasswordError = '';
	}

	function closeRegisterModal() {
		showRegisterModal = false;
	}

	function validateRegisterForm() {
		registerUsernameError = '';
		registerPasswordError = '';

		if (!registerUsername) {
			registerUsernameError = 'Username is required';
		} else if (registerUsername.length < 3) {
			registerUsernameError = 'Username must be at least 3 characters';
		}

		if (!registerPassword) {
			registerPasswordError = 'Password is required';
		} else if (registerPassword.length < 3) {
			registerPasswordError = 'Password must be at least 3 characters';
		}

		return !registerUsernameError && !registerPasswordError;
	}

	async function handleRegister() {
		if (!validateRegisterForm()) {
			registerError = 'Please fix the errors above';
			return;
		}

		try {
			registerLoading = true;
			registerError = '';
			registerSuccess = '';

			await apiClient.authPost('/register', {
				username: registerUsername,
				password: registerPassword,
				email: `${registerUsername}@demo.com`
			});

			registerSuccess = 'User created successfully!';
			
			// Clear form and close modal after success
			setTimeout(() => {
				closeRegisterModal();
				// Pre-fill login form with new user data
				username = registerUsername;
				password = registerPassword;
			}, 2000);

		} catch (err: any) {
			console.error('Registration failed:', err);
			if (err.message.includes('Username already registered') || err.message.includes('already exists')) {
				registerUsernameError = 'Username already exists';
				registerError = 'Username already exists. Please choose a different username.';
			} else {
				registerError = err.message || 'Registration failed. Please try again.';
			}
		} finally {
			registerLoading = false;
		}
	}

	function handleRegisterKeyPress(event: KeyboardEvent) {
		if (event.key === 'Enter') {
			handleRegister();
		}
	}
</script>

<div class="bg-white shadow rounded-lg p-6 w-full">
	<div>
		<h2 class="text-center text-3xl font-extrabold text-gray-900">
			Sign in to your account
		</h2>
	</div>
	<form class="mt-8 space-y-6" on:submit|preventDefault={handleLogin}>
		<div class="space-y-4">
			<div>
				<label for="username" class="sr-only">Username</label>
				<input
					id="username"
					name="username"
					type="text"
					required
					bind:value={username}
					on:keypress={handleKeyPress}
					class="relative block w-full px-3 py-2 border border-gray-300 placeholder-gray-500 text-gray-900 rounded-lg focus:outline-none focus:ring-blue-500 focus:border-blue-500 focus:z-10 sm:text-sm"
					placeholder="Username"
					disabled={loading}
				/>
			</div>
			<div>
				<label for="password" class="sr-only">Password</label>
				<input
					id="password"
					name="password"
					type="password"
					required
					bind:value={password}
					on:keypress={handleKeyPress}
					class="relative block w-full px-3 py-2 border border-gray-300 placeholder-gray-500 text-gray-900 rounded-lg focus:outline-none focus:ring-blue-500 focus:border-blue-500 focus:z-10 sm:text-sm"
					placeholder="Password"
					disabled={loading}
				/>
			</div>
		</div>

		{#if error}
			<div class="rounded-lg bg-red-50 p-4">
				<div class="text-sm text-red-700">
					{error}
				</div>
			</div>
		{/if}

		<div class="space-y-3">
			<button
				type="submit"
				disabled={loading}
				class="group relative w-full flex justify-center py-2 px-4 border border-transparent text-sm font-medium rounded-lg text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
			>
				{#if loading}
					<LoadingSpinner size="sm" color="white" />
					<span class="ml-2">Signing in...</span>
				{:else}
					Sign in
				{/if}
			</button>

			<button
				type="button"
				on:click={openRegisterModal}
				disabled={loading}
				class="w-full flex justify-center py-2 px-4 border border-gray-300 text-sm font-medium rounded-lg text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
			>
				Create Account
			</button>
		</div>
	</form>
</div>

<!-- Register Modal -->
{#if showRegisterModal}
	<div class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" on:click={closeRegisterModal}>
		<div class="bg-white rounded-lg p-6 w-full max-w-md mx-4" on:click|stopPropagation>
			<div class="flex justify-between items-center mb-4">
				<h3 class="text-lg font-medium text-gray-900">Create Account</h3>
				<button
					on:click={closeRegisterModal}
					class="text-gray-400 hover:text-gray-600"
				>
					<svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
					</svg>
				</button>
			</div>

			<form on:submit|preventDefault={handleRegister} class="space-y-4">
				<div>
					<label for="register-username" class="block text-sm font-medium text-gray-700">Username</label>
					<input
						id="register-username"
						name="register-username"
						type="text"
						required
						bind:value={registerUsername}
						on:keypress={handleRegisterKeyPress}
						class="mt-1 relative block w-full px-3 py-2 border {registerUsernameError ? 'border-red-300' : 'border-gray-300'} placeholder-gray-500 text-gray-900 rounded-lg focus:outline-none focus:ring-blue-500 focus:border-blue-500 focus:z-10 sm:text-sm"
						placeholder="Enter your username"
						disabled={registerLoading}
					/>
					{#if registerUsernameError}
						<p class="mt-1 text-sm text-red-600">{registerUsernameError}</p>
					{/if}
				</div>

				<div>
					<label for="register-password" class="block text-sm font-medium text-gray-700">Password</label>
					<input
						id="register-password"
						name="register-password"
						type="password"
						required
						bind:value={registerPassword}
						on:keypress={handleRegisterKeyPress}
						class="mt-1 relative block w-full px-3 py-2 border {registerPasswordError ? 'border-red-300' : 'border-gray-300'} placeholder-gray-500 text-gray-900 rounded-lg focus:outline-none focus:ring-blue-500 focus:border-blue-500 focus:z-10 sm:text-sm"
						placeholder="Enter your password"
						disabled={registerLoading}
					/>
					{#if registerPasswordError}
						<p class="mt-1 text-sm text-red-600">{registerPasswordError}</p>
					{/if}
				</div>

				{#if registerError}
					<div class="rounded-lg bg-red-50 p-4">
						<div class="text-sm text-red-700">
							{registerError}
						</div>
					</div>
				{/if}

				{#if registerSuccess}
					<div class="rounded-lg bg-green-50 p-4">
						<div class="text-sm text-green-700">
							{registerSuccess}
						</div>
					</div>
				{/if}

				<div class="flex space-x-3">
					<button
						type="button"
						on:click={closeRegisterModal}
						disabled={registerLoading}
						class="flex-1 py-2 px-4 border border-gray-300 text-sm font-medium rounded-lg text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
					>
						Cancel
					</button>
					<button
						type="submit"
						disabled={registerLoading}
						class="flex-1 py-2 px-4 border border-transparent text-sm font-medium rounded-lg text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50 disabled:cursor-not-allowed"
					>
						{#if registerLoading}
							<LoadingSpinner size="sm" color="white" />
						{:else}
							Create Account
						{/if}
					</button>
				</div>
			</form>
		</div>
	</div>
{/if}
