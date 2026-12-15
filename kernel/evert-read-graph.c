// SPDX-License-Identifier: GPL-2.0-only
// No device addresses, bus IDs, frame buffers, power or discovery requests.
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <errno.h>
#include <fcntl.h>
#include <linux/media.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

static unsigned int le16(const unsigned char *p)
{
    return p[0] | ((unsigned int)p[1] << 8);
}

static int bluetooth(void)
{
    /* HCI control channel, global MGMT Read Controller Index List only. */
    const struct {
        sa_family_t family;
        uint16_t dev;
        uint16_t channel;
    } addr = {AF_BLUETOOTH, 0xffff, 3};
    const unsigned char query[] = {3, 0, 255, 255, 0, 0};
    unsigned char response[1024];
    int fd = socket(AF_BLUETOOTH, SOCK_RAW | SOCK_CLOEXEC, 1);
    if (fd < 0) {
        printf("hci_socket_errno=%d\n", errno);
        return 1;
    }
    struct pollfd pfd = {.fd = fd, .events = POLLIN};
    int rc = 1;
    puts("hci_socket=ok");
    if (bind(fd, (const struct sockaddr *)&addr, sizeof(addr)) ||
        send(fd, query, sizeof(query), 0) != (ssize_t)sizeof(query)) {
        printf("hci_mgmt_errno=%d\n", errno);
        goto done;
    }
    for (int i = 0; i < 5 && poll(&pfd, 1, 1200) == 1; ++i) {
        ssize_t n = recv(fd, response, sizeof(response), MSG_TRUNC);
        if (n < 11 || n > (ssize_t)sizeof(response))
            continue;
        if (le16(response) != 1 || le16(response + 2) != 0xffff ||
            le16(response + 4) != n - 6 || le16(response + 6) != 3 ||
            response[8] != 0 || 11 + 2 * le16(response + 9) != n)
            continue;
        printf("hci_mgmt=ok controllers=%u\n", le16(response + 9));
        rc = 0;
        break;
    }
done:
    close(fd);
    return rc;
}

static int media(void)
{
    int found = 0;
    for (int i = 0; i < 16; ++i) {
        char path[32];
        snprintf(path, sizeof(path), "/dev/media%d", i);
        int fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
        if (fd < 0)
            continue;
        struct media_device_info info = {0};
        struct media_v2_topology graph = {0};
        if (ioctl(fd, MEDIA_IOC_DEVICE_INFO, &info) == 0 &&
            memmem(info.driver, sizeof(info.driver), "camss", 5) &&
            ioctl(fd, MEDIA_IOC_G_TOPOLOGY, &graph) == 0) {
            struct media_entity_desc entity = {0};
            unsigned int sensors = 0, seen = 0;
            for (unsigned int j = 0; j < graph.num_entities; ++j) {
                entity.id |= MEDIA_ENT_ID_FLAG_NEXT;
                if (ioctl(fd, MEDIA_IOC_ENUM_ENTITIES, &entity) != 0)
                    break;
                ++seen;
                if (entity.type == MEDIA_ENT_F_CAM_SENSOR)
                    ++sensors;
            }
            printf("camss entities=%u links=%u interfaces=%u pads=%u enumerated=%u sensors=%u\n",
                   graph.num_entities, graph.num_links, graph.num_interfaces,
                   graph.num_pads, seen, sensors);
            found |= seen && seen == graph.num_entities;
        }
        close(fd);
    }
    if (!found)
        puts("camss_graph=unverified");
    return !found;
}

int main(void)
{
    int rc = bluetooth();
    return rc | media();
}
