#include <dlfcn.h>
#include <inttypes.h>
#include <stdio.h>
#include <time.h>
#include <poll.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <linux/sync_file.h>
#include <stdlib.h>
#include <string.h>
#include <vulkan/vulkan.h>
/* Android loader/ICD interface, absent from public NDK headers. */
typedef VkResult (VKAPI_PTR *PFN_vkQueueSignalReleaseImageANDROID)(
    VkQueue, uint32_t, const VkSemaphore *, VkImage, int *);

static const uint32_t vert_spv[] =
#include "vert.inc"
;
static const uint32_t frag_spv[] =
#include "frag.inc"
;
enum { W = 1280, H = 720, BYTES = W * H * 4 };

#define REQUIRE(cond) do { if (!(cond)) { fprintf(stderr, "Failed: %s\n", #cond); return 1; } } while (0)
#define CHECK(call) do { VkResult result = (call); if (result != VK_SUCCESS) { fprintf(stderr, "%s returned %d\n", #call, result); return 1; } } while (0)
#define INSTANCE_PROC(name) PFN_##name name = (PFN_##name)get_instance(instance, #name); REQUIRE(name)
#define DEVICE_PROC(name) PFN_##name name = (PFN_##name)vkGetDeviceProcAddr(device, #name); REQUIRE(name)

static uint32_t memory_type(const VkPhysicalDeviceMemoryProperties *props,
                            uint32_t mask, VkMemoryPropertyFlags flags)
{
    for (uint32_t i = 0; i < props->memoryTypeCount; i++) {
        if ((mask & (1u << i)) && (props->memoryTypes[i].propertyFlags & flags) == flags)
            return i;
    }
    return UINT32_MAX;
}

static uint64_t time_ns(clockid_t clock)
{
    struct timespec t;
    if (clock_gettime(clock, &t))
        abort();
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}

int main(int argc, char **argv)
{
    REQUIRE(argc == 3);
    int release = !strcmp(argv[2], "release");
    int sync_fd = release || !strcmp(argv[2], "sync-fd");
    int replay = !strcmp(argv[2], "replay");
    int rgba = replay || sync_fd || !strcmp(argv[2], "rgba");
    int finite = !strcmp(argv[2], "finite");
    REQUIRE(rgba || finite || !strcmp(argv[2], "native"));
    void *library = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
    if (!library) {
        fprintf(stderr, "%s\n", dlerror());
        return 1;
    }
    REQUIRE(dlsym(library, "HMI"));
    PFN_vkGetInstanceProcAddr get_instance = (PFN_vkGetInstanceProcAddr)dlsym(library, "vk_icdGetInstanceProcAddr");
    REQUIRE(get_instance);
    VkInstance instance = VK_NULL_HANDLE;
    INSTANCE_PROC(vkCreateInstance);
    VkApplicationInfo app = { .sType = VK_STRUCTURE_TYPE_APPLICATION_INFO, .apiVersion = VK_API_VERSION_1_2 };
    VkInstanceCreateInfo instance_info = { .sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, .pApplicationInfo = &app };
    CHECK(vkCreateInstance(&instance_info, NULL, &instance));
    INSTANCE_PROC(vkEnumeratePhysicalDevices);
    INSTANCE_PROC(vkGetPhysicalDeviceProperties);
    INSTANCE_PROC(vkGetPhysicalDeviceQueueFamilyProperties);
    INSTANCE_PROC(vkGetPhysicalDeviceMemoryProperties);
    INSTANCE_PROC(vkGetPhysicalDeviceFormatProperties);
    INSTANCE_PROC(vkCreateDevice);
    INSTANCE_PROC(vkGetDeviceProcAddr);

    uint32_t count = 1;
    VkPhysicalDevice physical;
    CHECK(vkEnumeratePhysicalDevices(instance, &count, &physical));
    REQUIRE(count == 1);
    VkPhysicalDeviceProperties props;
    vkGetPhysicalDeviceProperties(physical, &props);
    printf("Vulkan ICD loaded on %s\n", props.deviceName);
    INSTANCE_PROC(vkGetPhysicalDeviceProperties2);
    VkPhysicalDeviceDriverProperties driver = { .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRIVER_PROPERTIES };
    VkPhysicalDeviceProperties2 info = { .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2, .pNext = &driver };
    vkGetPhysicalDeviceProperties2(physical, &info);
    printf("Driver %s %s device 0x%x API %d.%d\n", driver.driverName, driver.driverInfo,props.deviceID,VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion));
    fflush(stdout);
    REQUIRE(props.deviceID == 0x90800011 && !strcmp(driver.driverName, "rutabaga"));
    if (!strcmp(argv[2], "native")) {
        INSTANCE_PROC(vkEnumerateDeviceExtensionProperties);
        INSTANCE_PROC(vkGetPhysicalDeviceFeatures2);
        uint32_t n = 0;
        CHECK(vkEnumerateDeviceExtensionProperties(physical, NULL, &n, NULL));
        VkExtensionProperties *ext = calloc(n, sizeof(*ext));
        REQUIRE(ext);
        CHECK(vkEnumerateDeviceExtensionProperties(physical, NULL, &n, ext));
        int advertised = 0;
        for (uint32_t i = 0; i < n; ++i)
            advertised |= !strcmp(ext[i].extensionName,
                VK_EXT_MULTISAMPLED_RENDER_TO_SINGLE_SAMPLED_EXTENSION_NAME);
        free(ext);
        VkPhysicalDeviceMultisampledRenderToSingleSampledFeaturesEXT ms = {
            .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MULTISAMPLED_RENDER_TO_SINGLE_SAMPLED_FEATURES_EXT
        };
        VkPhysicalDeviceFeatures2 features = {
            .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2, .pNext = &ms
        };
        vkGetPhysicalDeviceFeatures2(physical, &features);
        printf("MSRTSS extension=%d feature=%u colorSamples=%#x\n",
               advertised, ms.multisampledRenderToSingleSampled,
               props.limits.framebufferColorSampleCounts);
        REQUIRE(advertised == ms.multisampledRenderToSingleSampled);
        if (getenv("G77_EXPECT_NO_MSRTSS")) {
            REQUIRE(!advertised);
            REQUIRE(props.limits.framebufferColorSampleCounts & VK_SAMPLE_COUNT_4_BIT);
        }
    }
    VkFormat format = rgba ? VK_FORMAT_R8G8B8A8_UNORM : VK_FORMAT_B10G11R11_UFLOAT_PACK32;
    VkFormatProperties format_props;
    vkGetPhysicalDeviceFormatProperties(physical, format, &format_props);
    REQUIRE(format_props.optimalTilingFeatures & VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT);

    VkQueueFamilyProperties queues[16];
    count = 16;
    vkGetPhysicalDeviceQueueFamilyProperties(physical, &count, queues);
    uint32_t family = 0;
    while (family < count && !(queues[family].queueFlags & VK_QUEUE_GRAPHICS_BIT))
        ++family;
    REQUIRE(family < count);
    float priority = 1.0f;
    VkDeviceQueueCreateInfo q_ci = { .sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
        .queueFamilyIndex = family, .queueCount = 1, .pQueuePriorities = &priority };
    VkDeviceCreateInfo dev_ci = { .sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,
        .queueCreateInfoCount = 1, .pQueueCreateInfos = &q_ci };
    const char *extensions[] = { VK_KHR_EXTERNAL_SEMAPHORE_FD_EXTENSION_NAME,
                                 VK_KHR_EXTERNAL_FENCE_FD_EXTENSION_NAME,
                                 "VK_ANDROID_native_buffer" };
    if (sync_fd) {
        dev_ci.enabledExtensionCount = release ? 3 : 2;
        dev_ci.ppEnabledExtensionNames = extensions;
    }
    VkDevice device;
    CHECK(vkCreateDevice(physical, &dev_ci, NULL, &device));
    DEVICE_PROC(vkGetDeviceQueue);
    DEVICE_PROC(vkCreateImage);
    DEVICE_PROC(vkGetImageMemoryRequirements);
    DEVICE_PROC(vkAllocateMemory);
    DEVICE_PROC(vkBindImageMemory);
    DEVICE_PROC(vkCreateImageView);
    DEVICE_PROC(vkCreateBuffer);
    DEVICE_PROC(vkGetBufferMemoryRequirements);
    DEVICE_PROC(vkBindBufferMemory);
    DEVICE_PROC(vkCreateRenderPass);
    DEVICE_PROC(vkCreateFramebuffer);
    DEVICE_PROC(vkCreateShaderModule);
    DEVICE_PROC(vkCreatePipelineLayout);
    DEVICE_PROC(vkCreateGraphicsPipelines);
    DEVICE_PROC(vkCreateCommandPool);
    DEVICE_PROC(vkAllocateCommandBuffers);
    DEVICE_PROC(vkBeginCommandBuffer);
    DEVICE_PROC(vkCmdBeginRenderPass);
    DEVICE_PROC(vkCmdBindPipeline);
    DEVICE_PROC(vkCmdDraw);
    DEVICE_PROC(vkCmdEndRenderPass);
    DEVICE_PROC(vkCmdCopyImageToBuffer);
    DEVICE_PROC(vkCmdPipelineBarrier);
    DEVICE_PROC(vkEndCommandBuffer);
    DEVICE_PROC(vkQueueSubmit);
    DEVICE_PROC(vkQueueWaitIdle);
    DEVICE_PROC(vkMapMemory);
    DEVICE_PROC(vkUnmapMemory);

    VkQueue queue;
    vkGetDeviceQueue(device, family, 0, &queue);
    VkPhysicalDeviceMemoryProperties memory_props;
    vkGetPhysicalDeviceMemoryProperties(physical, &memory_props);
    VkImageCreateInfo image_info = { .sType = VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,
        .imageType = VK_IMAGE_TYPE_2D, .format = format, .extent = {W, H, 1}, .mipLevels = 1,
        .arrayLayers = 1, .samples = VK_SAMPLE_COUNT_1_BIT, .tiling = VK_IMAGE_TILING_OPTIMAL,
        .usage = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT };
    VkImage image;
    CHECK(vkCreateImage(device, &image_info, NULL, &image));
    VkMemoryRequirements req;
    vkGetImageMemoryRequirements(device, image, &req);
    VkMemoryAllocateInfo alloc = { .sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
        .allocationSize = req.size, .memoryTypeIndex = memory_type(&memory_props, req.memoryTypeBits, 0) };
    REQUIRE(alloc.memoryTypeIndex != UINT32_MAX);
    VkDeviceMemory image_memory;
    CHECK(vkAllocateMemory(device, &alloc, NULL, &image_memory));
    CHECK(vkBindImageMemory(device, image, image_memory, 0));
    VkImageViewCreateInfo view_info = { .sType = VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO, .image = image,
        .viewType = VK_IMAGE_VIEW_TYPE_2D, .format = format,
        .subresourceRange = { VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1 } };
    VkImageView view;
    CHECK(vkCreateImageView(device, &view_info, NULL, &view));

    VkBufferCreateInfo buf_info = { .sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO, .size = BYTES,
        .usage = VK_BUFFER_USAGE_TRANSFER_DST_BIT };
    VkBuffer buffer;
    CHECK(vkCreateBuffer(device, &buf_info, NULL, &buffer));
    vkGetBufferMemoryRequirements(device, buffer, &req);
    alloc.allocationSize = req.size;
    alloc.memoryTypeIndex = memory_type(&memory_props, req.memoryTypeBits,
        VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    REQUIRE(alloc.memoryTypeIndex != UINT32_MAX);
    VkDeviceMemory buffer_memory;
    CHECK(vkAllocateMemory(device, &alloc, NULL, &buffer_memory));
    CHECK(vkBindBufferMemory(device, buffer, buffer_memory, 0));

    VkAttachmentDescription attachment = { .format = format, .samples = VK_SAMPLE_COUNT_1_BIT,
        .loadOp = VK_ATTACHMENT_LOAD_OP_CLEAR, .storeOp = VK_ATTACHMENT_STORE_OP_STORE,
        .stencilLoadOp = VK_ATTACHMENT_LOAD_OP_DONT_CARE, .stencilStoreOp = VK_ATTACHMENT_STORE_OP_DONT_CARE,
        .initialLayout = VK_IMAGE_LAYOUT_UNDEFINED, .finalLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL };
    VkAttachmentReference color = { 0, VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL };
    VkSubpassDescription subpass = { .pipelineBindPoint = VK_PIPELINE_BIND_POINT_GRAPHICS,
        .colorAttachmentCount = 1, .pColorAttachments = &color };
    VkSubpassDependency dependency = { .srcSubpass = 0, .dstSubpass = VK_SUBPASS_EXTERNAL,
        .srcStageMask = VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT, .dstStageMask = VK_PIPELINE_STAGE_TRANSFER_BIT,
        .srcAccessMask = VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT, .dstAccessMask = VK_ACCESS_TRANSFER_READ_BIT };
    VkRenderPassCreateInfo pass_info = { .sType = VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,
        .attachmentCount = 1, .pAttachments = &attachment, .subpassCount = 1, .pSubpasses = &subpass,
        .dependencyCount = 1, .pDependencies = &dependency };
    VkRenderPass pass;
    CHECK(vkCreateRenderPass(device, &pass_info, NULL, &pass));
    VkFramebufferCreateInfo frame_info = { .sType = VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,
        .renderPass = pass, .attachmentCount = 1, .pAttachments = &view, .width = W, .height = H, .layers = 1 };
    VkFramebuffer frame;
    CHECK(vkCreateFramebuffer(device, &frame_info, NULL, &frame));

    VkShaderModuleCreateInfo sm_info = { .sType = VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO };
    VkPipelineShaderStageCreateInfo stages[2] = {
        { .sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO, .stage = VK_SHADER_STAGE_VERTEX_BIT, .pName = "main" },
        { .sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO, .stage = VK_SHADER_STAGE_FRAGMENT_BIT, .pName = "main" },
    };
    sm_info.codeSize = sizeof(vert_spv);
    sm_info.pCode = vert_spv;
    CHECK(vkCreateShaderModule(device, &sm_info, NULL, &stages[0].module));
    sm_info.codeSize = sizeof(frag_spv);
    sm_info.pCode = frag_spv;
    CHECK(vkCreateShaderModule(device, &sm_info, NULL, &stages[1].module));
    VkPipelineLayoutCreateInfo layout_info = { .sType = VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO };
    VkPipelineLayout layout;
    CHECK(vkCreatePipelineLayout(device, &layout_info, NULL, &layout));

    VkPipelineVertexInputStateCreateInfo vi = { .sType = VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO };
    VkPipelineInputAssemblyStateCreateInfo ia = { .sType = VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO,
        .topology = VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST };
    VkViewport viewport = { 0, 0, W, H, 0, 1 };
    VkRect2D area = { {0, 0}, {W, H} };
    VkPipelineViewportStateCreateInfo vp = { .sType = VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO,
        .viewportCount = 1, .pViewports = &viewport, .scissorCount = 1, .pScissors = &area };
    VkPipelineRasterizationStateCreateInfo raster = { .sType = VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO,
        .polygonMode = VK_POLYGON_MODE_FILL, .lineWidth = 1.0f };
    VkPipelineMultisampleStateCreateInfo samples = { .sType = VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO,
        .rasterizationSamples = VK_SAMPLE_COUNT_1_BIT };
    VkPipelineColorBlendAttachmentState color_blend = { .colorWriteMask = 0xf };
    VkPipelineColorBlendStateCreateInfo blend = { .sType = VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO,
        .attachmentCount = 1, .pAttachments = &color_blend };
    VkGraphicsPipelineCreateInfo pipeline_info = { .sType = VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO,
        .stageCount = 2, .pStages = stages, .pVertexInputState = &vi, .pInputAssemblyState = &ia,
        .pViewportState = &vp, .pRasterizationState = &raster, .pMultisampleState = &samples,
        .pColorBlendState = &blend, .layout = layout, .renderPass = pass };
    VkPipeline pipeline;
    CHECK(vkCreateGraphicsPipelines(device, VK_NULL_HANDLE, 1, &pipeline_info, NULL, &pipeline));

    VkCommandPoolCreateInfo pool_info = { .sType = VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO, .queueFamilyIndex = family };
    VkCommandPool pool;
    CHECK(vkCreateCommandPool(device, &pool_info, NULL, &pool));
    VkCommandBufferAllocateInfo cmds_info = { .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,
        .commandPool = pool, .level = VK_COMMAND_BUFFER_LEVEL_PRIMARY, .commandBufferCount = 1 };
    VkCommandBuffer cmd;
    CHECK(vkAllocateCommandBuffers(device, &cmds_info, &cmd));
    VkCommandBufferBeginInfo cmd_begin = { .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,
        .flags = replay ? 0 : VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT };
    CHECK(vkBeginCommandBuffer(cmd, &cmd_begin));
    VkClearValue clear = {0};
    VkRenderPassBeginInfo begin = { .sType = VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,
        .renderPass = pass, .framebuffer = frame, .renderArea = area, .clearValueCount = 1, .pClearValues = &clear };
    /* Each pass discards the image. Save its strip before the next
     * layout transition, assembling one complete image in the buffer. */
    const int width = replay ? 64 : W;
    for (int x = 0; x < W; x += width) {
        if (x)
            vkCmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_TRANSFER_BIT,
                VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, 0, 0, NULL, 0, NULL, 0, NULL);
        begin.renderArea.offset.x = x;
        begin.renderArea.extent.width = width;
        vkCmdBeginRenderPass(cmd, &begin, VK_SUBPASS_CONTENTS_INLINE);
        vkCmdBindPipeline(cmd, VK_PIPELINE_BIND_POINT_GRAPHICS, pipeline);
        vkCmdDraw(cmd, 3, 1, 0, 0);
        vkCmdEndRenderPass(cmd);
        VkBufferImageCopy copy = { .bufferOffset = x * sizeof(uint32_t), .bufferRowLength = W,
            .imageSubresource = { VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1 },
            .imageOffset = {x, 0, 0}, .imageExtent = {width, H, 1} };
        vkCmdCopyImageToBuffer(cmd, image, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, buffer, 1, &copy);
    }
    VkMemoryBarrier barrier = { .sType = VK_STRUCTURE_TYPE_MEMORY_BARRIER,
        .srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT, .dstAccessMask = VK_ACCESS_HOST_READ_BIT };
    vkCmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_PIPELINE_STAGE_HOST_BIT, 0, 1, &barrier, 0, NULL, 0, NULL);
    CHECK(vkEndCommandBuffer(cmd));
    VkSubmitInfo submit = { .sType = VK_STRUCTURE_TYPE_SUBMIT_INFO, .commandBufferCount = 1, .pCommandBuffers = &cmd };
    if (replay) {
        enum { WARMUP = 8, GROUPS = 5, ROUNDS = 16 };
        void *dst;
        CHECK(vkMapMemory(device, buffer_memory, 0, BYTES, 0, &dst));
        uint32_t *pixels = dst;
        uint64_t cpu = 0, wall = 0;
        for (int r = -WARMUP; r < GROUPS * ROUNDS; r++) {
            /* Detect missed work even when a previous iteration passed. */
            for (int x = 0; x < W; x += width)
                pixels[((r + WARMUP) * 7 % H) * W + x] = 0;
            uint64_t start = time_ns(CLOCK_MONOTONIC);
            uint64_t before = time_ns(CLOCK_THREAD_CPUTIME_ID);
            CHECK(vkQueueSubmit(queue, 1, &submit, VK_NULL_HANDLE));
            uint64_t elapsed = time_ns(CLOCK_THREAD_CPUTIME_ID) - before;
            CHECK(vkQueueWaitIdle(queue));
            if (r >= 0) {
                wall += time_ns(CLOCK_MONOTONIC) - start;
                cpu += elapsed;
            }
            for (int x = 0; x < W; x += width) {
                int y = (r + WARMUP) * 7 % H;
                REQUIRE(pixels[y * W + x] == ((y / 16) & 1 ? 0xffffffffu : 0xff4080ffu));
            }
            if (r >= 0 && (r + 1) % ROUNDS == 0) {
                printf("replay passes=%d group=%d rounds=%d submit_cpu_us=%.2f total_us=%.2f\n",
                       W / width, r / ROUNDS, ROUNDS, cpu / (ROUNDS * 1e3), wall / (ROUNDS * 1e3));
                cpu = wall = 0;
            }
        }
        vkUnmapMemory(device, buffer_memory);
    } else if (sync_fd) {
        DEVICE_PROC(vkCreateSemaphore);
        DEVICE_PROC(vkCreateFence);
        DEVICE_PROC(vkGetSemaphoreFdKHR);
        DEVICE_PROC(vkGetFenceFdKHR);
        DEVICE_PROC(vkGetFenceStatus);
        DEVICE_PROC(vkDestroySemaphore);
        DEVICE_PROC(vkDestroyFence);
        VkExportSemaphoreCreateInfo sem_export = { .sType = VK_STRUCTURE_TYPE_EXPORT_SEMAPHORE_CREATE_INFO,
            .handleTypes = VK_EXTERNAL_SEMAPHORE_HANDLE_TYPE_SYNC_FD_BIT };
        VkExportFenceCreateInfo fence_export = { .sType = VK_STRUCTURE_TYPE_EXPORT_FENCE_CREATE_INFO,
            .handleTypes = VK_EXTERNAL_FENCE_HANDLE_TYPE_SYNC_FD_BIT };
        VkSemaphoreCreateInfo sem_info = { .sType = VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO, .pNext = &sem_export };
        VkFenceCreateInfo fence_info = { .sType = VK_STRUCTURE_TYPE_FENCE_CREATE_INFO, .pNext = &fence_export };
        VkSemaphore sem;
        VkFence fence;
        CHECK(vkCreateSemaphore(device, &sem_info, NULL, &sem));
        CHECK(vkCreateFence(device, &fence_info, NULL, &fence));
        submit.signalSemaphoreCount = 1;
        submit.pSignalSemaphores = &sem;
        CHECK(vkQueueSubmit(queue, 1, &submit, fence));
        VkSemaphoreGetFdInfoKHR sem_get = { .sType = VK_STRUCTURE_TYPE_SEMAPHORE_GET_FD_INFO_KHR,
            .semaphore = sem, .handleType = VK_EXTERNAL_SEMAPHORE_HANDLE_TYPE_SYNC_FD_BIT };
        VkFenceGetFdInfoKHR fence_get = { .sType = VK_STRUCTURE_TYPE_FENCE_GET_FD_INFO_KHR,
            .fence = fence, .handleType = VK_EXTERNAL_FENCE_HANDLE_TYPE_SYNC_FD_BIT };
        int sem_fd = -2, fence_fd = -2;
        if (release) {
            /* Exercise the ICD release semaphore path without a window. */
            DEVICE_PROC(vkQueueSignalReleaseImageANDROID);
            CHECK(vkQueueSignalReleaseImageANDROID(queue, 1, &sem, image, &sem_fd));
        } else {
            CHECK(vkGetSemaphoreFdKHR(device, &sem_get, &sem_fd));
        }
        CHECK(vkGetFenceFdKHR(device, &fence_get, &fence_fd));
        int fds[] = {sem_fd, fence_fd};
        for (unsigned i = 0; i < 2; i++) {
            if (strstr(driver.driverInfo, "mt6893-g77-b5 ")) {
                REQUIRE(fds[i] == -1);
                continue;
            }
            REQUIRE(fds[i] >= 0);
            struct pollfd pfd = { .fd = fds[i], .events = POLLIN };
            REQUIRE(poll(&pfd, 1, 1000) == 1 && pfd.revents == POLLIN);
            struct sync_file_info file = {0};
            REQUIRE(ioctl(fds[i], SYNC_IOC_FILE_INFO, &file) == 0 && file.status == 1);
            REQUIRE(close(fds[i]) == 0);
        }
        REQUIRE(vkGetFenceStatus(device, fence) == VK_NOT_READY);
        printf("SYNC_FD completed semaphore=%d fence=%d, fence reset OK\n", sem_fd, fence_fd);
        vkDestroySemaphore(device, sem, NULL);
        vkDestroyFence(device, fence, NULL);
    } else {
        CHECK(vkQueueSubmit(queue, 1, &submit, VK_NULL_HANDLE));
    }
    CHECK(vkQueueWaitIdle(queue));
    void *mapped;
    CHECK(vkMapMemory(device, buffer_memory, 0, BYTES, 0, &mapped));
    const uint32_t normal = rgba ? 0xff4080ffu : (13u << 27) | (14u << 17) | (15u << 6);
    const uint32_t bright = rgba ? 0xffffffffu : finite ? 0xf7fdffbfu : 0xf83e07c0u;
    unsigned errors = 0;
    const uint32_t *pixels = mapped;
    for (int y = 0; y < H; y++) {
        for (int x = 0; x < W; x++) {
            uint32_t expected = ((x / 32 + y / 16) & 1) ? bright : normal;
            if (pixels[y * W + x] != expected && !errors++)
                fprintf(stderr, "(%d,%d) got %#x expected %#x\n",
                        x, y, pixels[y * W + x], expected);
        }
    }
    printf("%s %dx%d normal=%#x bright=%#x errors=%u/%d\n",
           argv[2], W, H, pixels[0], pixels[32], errors, W * H);
    vkUnmapMemory(device, buffer_memory);
    DEVICE_PROC(vkDestroyCommandPool);
    DEVICE_PROC(vkDestroyPipeline);
    DEVICE_PROC(vkDestroyPipelineLayout);
    DEVICE_PROC(vkDestroyShaderModule);
    DEVICE_PROC(vkDestroyFramebuffer);
    DEVICE_PROC(vkDestroyRenderPass);
    DEVICE_PROC(vkDestroyImageView);
    DEVICE_PROC(vkDestroyImage);
    DEVICE_PROC(vkDestroyBuffer);
    DEVICE_PROC(vkFreeMemory);
    DEVICE_PROC(vkDestroyDevice);
    INSTANCE_PROC(vkDestroyInstance);
    fflush(stdout);
    vkDestroyCommandPool(device, pool, NULL);
    vkDestroyPipeline(device, pipeline, NULL);
    vkDestroyPipelineLayout(device, layout, NULL);
    vkDestroyShaderModule(device, stages[0].module, NULL);
    vkDestroyShaderModule(device, stages[1].module, NULL);
    vkDestroyFramebuffer(device, frame, NULL);
    vkDestroyRenderPass(device, pass, NULL);
    vkDestroyImageView(device, view, NULL);
    vkDestroyImage(device, image, NULL);
    vkDestroyBuffer(device, buffer, NULL);
    vkFreeMemory(device, image_memory, NULL);
    vkFreeMemory(device, buffer_memory, NULL);
    vkDestroyDevice(device, NULL);
    vkDestroyInstance(instance, NULL);
    puts("teardown OK");
    return errors ? 2 : 0;
}
