/* Makes every core of a fast computer slower, to see how the cart's programs do on a slow one. Never for the Pi itself.
 *     gcc -O2 -pthread slow_cores.c -o slow_cores && sudo ./slow_cores 0.55        # takes 55 % of each core away
 * One thread per core at real-time priority works for that share of every millisecond and sleeps for the rest. */
#define _GNU_SOURCE
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>

#define TURN 1000000L /* ns */
static double share;

static long long now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000000000LL + t.tv_nsec;
}

static void *work(void *arg) {
    cpu_set_t one;
    CPU_ZERO(&one);
    CPU_SET((long)arg, &one);
    struct sched_param p = {.sched_priority = 50};
    if (pthread_setaffinity_np(pthread_self(), sizeof one, &one) || pthread_setschedparam(pthread_self(), SCHED_FIFO, &p)) {
        fprintf(stderr, "not allowed: run it as root\n");
        exit(1);
    }
    for (long long next = now();;) {
        long long end = now() + (long long)(share * TURN);
        while (now() < end) {
        }
        next += TURN;
        if (next < now()) next = now() + (long long)((1 - share) * TURN);
        struct timespec t = {next / 1000000000LL, next % 1000000000LL};
        clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &t, NULL);
    }
    return NULL;
}

int main(int n, char **v) {
    share = n > 1 ? atof(v[1]) : 0;
    if (share <= 0 || share > .9) return fprintf(stderr, "a share from 0 to 0.9\n"), 1;
    long cores = sysconf(_SC_NPROCESSORS_ONLN);
    pthread_t t;
    for (long i = 0; i < cores; i++) pthread_create(&t, NULL, work, (void *)i);
    pause();
}
