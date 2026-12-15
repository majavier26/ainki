import { Alert, Anchor, Button, PasswordInput, Stack, Text, TextInput } from '@mantine/core'
import { useState, type FormEvent } from 'react'
import { z } from 'zod'
import { ApiError } from '../../api/http'
import { useSignIn, useSignUp } from '../../api/queries/me'

type Mode = 'sign-in' | 'sign-up'

const MIN_PASSWORD = 12

const signInFields = z.object({ email: z.string(), password: z.string() })
const signUpFields = signInFields.extend({ display_name: z.string() })

const deviceTimezone = (): string => Intl.DateTimeFormat().resolvedOptions().timeZone

const messageFor = (error: unknown, mode: Mode): string => {
  if (!(error instanceof ApiError)) return 'Something went wrong. Check your connection.'
  switch (error.status) {
    case 401:
      return 'Wrong email or password.'
    case 403:
      return "This email can't create an account."
    case 409:
      return 'That email already has an account. Sign in instead.'
    case 422:
      return mode === 'sign-up'
        ? `Check the fields: the password needs at least ${MIN_PASSWORD} characters.`
        : 'Check the email and password.'
    default:
      return error.message
  }
}

type Props = { onSignedIn: () => void }

/** Sign in, or switch to sign up. Owns both mutations. */
export const AuthPanel = ({ onSignedIn }: Props) => {
  const [mode, setMode] = useState<Mode>('sign-in')
  const signIn = useSignIn()
  const signUp = useSignUp()
  const active = mode === 'sign-in' ? signIn : signUp

  const onSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    if (mode === 'sign-in') {
      const fields = signInFields.parse({
        email: form.get('email'),
        password: form.get('password'),
      })
      signIn.mutate(fields, { onSuccess: onSignedIn })
    } else {
      const fields = signUpFields.parse({
        email: form.get('email'),
        password: form.get('password'),
        display_name: form.get('display_name'),
      })
      signUp.mutate(
        {
          email: fields.email,
          password: fields.password,
          displayName: fields.display_name,
          timezone: deviceTimezone(),
        },
        { onSuccess: onSignedIn },
      )
    }
  }

  const switchMode = () => {
    signIn.reset()
    signUp.reset()
    setMode(mode === 'sign-in' ? 'sign-up' : 'sign-in')
  }

  return (
    <form onSubmit={onSubmit} noValidate={false}>
      <Stack gap="md">
        {mode === 'sign-up' && (
          <TextInput name="display_name" label="Your name" autoComplete="nickname" required />
        )}
        <TextInput name="email" type="email" label="Email" autoComplete="email" required />
        <PasswordInput
          name="password"
          label="Password"
          autoComplete={mode === 'sign-in' ? 'current-password' : 'new-password'}
          minLength={mode === 'sign-up' ? MIN_PASSWORD : undefined}
          description={mode === 'sign-up' ? `At least ${MIN_PASSWORD} characters` : undefined}
          required
        />
        {active.isError && (
          <Alert color="red" variant="light" role="alert">
            {messageFor(active.error, mode)}
          </Alert>
        )}
        <Button type="submit" size="md" loading={active.isPending}>
          {mode === 'sign-in' ? 'Sign in' : 'Create account'}
        </Button>
        <Text size="sm" ta="center">
          {mode === 'sign-in' ? 'New here? ' : 'Have an account? '}
          <Anchor component="button" type="button" onClick={switchMode}>
            {mode === 'sign-in' ? 'Create an account' : 'Sign in'}
          </Anchor>
        </Text>
      </Stack>
    </form>
  )
}
