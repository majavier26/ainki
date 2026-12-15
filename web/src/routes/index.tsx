import { Container, Text, Title } from '@mantine/core'
import { useQuery } from '@tanstack/react-query'
import { createFileRoute } from '@tanstack/react-router'
import { healthQuery } from '../api/queries/health'

export const Route = createFileRoute('/')({
  component: HomePage,
})

function HomePage() {
  const health = useQuery(healthQuery)

  const status = health.isPending
    ? 'Checking the API…'
    : health.isError
      ? 'The API is unreachable'
      : 'The API is healthy'

  return (
    <Container size="xs" py="xl">
      <Title order={1}>Language app</Title>
      <Text mt="sm" c={health.isError ? 'red' : undefined}>
        {status}
      </Text>
    </Container>
  )
}
