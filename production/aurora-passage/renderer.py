"""Headless OpenGL ES renderer for the 3D scenes."""

import ctypes as C
from functools import lru_cache
import os
from pathlib import Path

import numpy as np

from scenes import SCENES, geography, position, travelers, unit

HERE = Path(__file__).resolve().parent
V = C.c_void_p
I = C.c_int
U = C.c_uint
F = C.c_float
S = C.c_char_p
B = C.c_ubyte

SKY_VERTEX = """#version 300 es
out vec2 screen;
void main() {
    vec2 corner = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));
    screen = corner * 2. - 1.;
    gl_Position = vec4(screen, 0.9998, 1.);
}
"""

OBJECT_VERTEX = """#version 300 es
precision highp float;
layout(location=0) in vec3 xyz;
layout(location=1) in vec3 direction;
layout(location=2) in vec3 color;
layout(location=3) in float kind;

uniform vec3 eye, forward, right, up;
uniform float aspect, focal;
out vec3 world, normal, pigment;
out float material;

void main() {
    vec3 relative = xyz - eye;
    float depth = dot(forward, relative);
    gl_Position = vec4(dot(right, relative) / (aspect * focal), dot(up, relative) / focal,
                       (350.06 / 349.94) * depth - (42. / 349.94), depth);
    world = xyz;
    normal = direction;
    pigment = color;
    material = kind;
}
"""


def function(library, name, returns, *arguments):
    func = getattr(library, name)
    func.restype = returns
    func.argtypes = arguments
    return func


def context(width, height):
    os.environ.setdefault("EGL_PLATFORM", "surfaceless")
    egl = C.CDLL("libEGL.so.1")
    display = function(egl, "eglGetDisplay", V, V)(None)
    init = function(egl, "eglInitialize", U, V, V, V)
    bind = function(egl, "eglBindAPI", U, U)
    if not display or not init(display, None, None) or not bind(0x30A0):
        raise RuntimeError("EGL could not initialize an OpenGL ES display.")

    choose = function(egl, "eglChooseConfig", U, V, V, C.POINTER(V), I, C.POINTER(I))
    attributes = (I * 15)(0x3033, 1, 0x3040, 0x40, 0x3024, 8, 0x3023, 8, 0x3022, 8,
                          0x3025, 24, 0x3021, 8, 0x3038)
    config, match = V(), I()
    if not choose(display, attributes, C.byref(config), 1, C.byref(match)) or not match.value:
        raise RuntimeError("EGL could not select an RGB surface with a depth buffer.")

    surface_attributes = (I * 5)(0x3057, width, 0x3056, height, 0x3038)
    surface = function(egl, "eglCreatePbufferSurface", V, V, V, V)(display, config, surface_attributes)
    context_attributes = (I * 3)(0x3098, 3, 0x3038)
    instance = function(egl, "eglCreateContext", V, V, V, V, V)(display, config, None, context_attributes)
    current = function(egl, "eglMakeCurrent", U, V, V, V, V)
    if not surface or not instance or not current(display, surface, surface, instance):
        raise RuntimeError("EGL could not make the off-screen context current.")
    return C.CDLL("libGLESv2.so.2")


class Render:
    def __init__(self, width, height):
        self.width, self.height = width, height
        api = context(width, height)
        bindings = {
            "CreateShader": (U, U), "ShaderSource": (None, U, I, C.POINTER(S), V),
            "CompileShader": (None, U), "GetShaderiv": (None, U, U, C.POINTER(I)),
            "GetShaderInfoLog": (None, U, I, V, V),
            "CreateProgram": (U,), "AttachShader": (None, U, U), "LinkProgram": (None, U),
            "GetProgramiv": (None, U, U, C.POINTER(I)), "GetProgramInfoLog": (None, U, I, V, V),
            "DeleteShader": (None, U), "UseProgram": (None, U),
            "GetUniformLocation": (I, U, S), "Uniform1f": (None, I, F), "Uniform1i": (None, I, I),
            "Uniform2f": (None, I, F, F), "Uniform3f": (None, I, F, F, F),
            "GenBuffers": (None, I, C.POINTER(U)), "BindBuffer": (None, U, U),
            "BufferData": (None, U, C.c_ssize_t, V, U),
            "GenVertexArrays": (None, I, C.POINTER(U)), "BindVertexArray": (None, U),
            "EnableVertexAttribArray": (None, U), "VertexAttribPointer": (None, U, I, U, B, I, V),
            "Viewport": (None, I, I, I, I), "Enable": (None, U), "Disable": (None, U),
            "ClearColor": (None, F, F, F, F),
            "GenFramebuffers": (None, I, C.POINTER(U)), "BindFramebuffer": (None, U, U),
            "GenTextures": (None, I, C.POINTER(U)), "BindTexture": (None, U, U),
            "TexImage2D": (None, U, I, I, I, I, I, U, U, V),
            "TexParameteri": (None, U, U, I),
            "FramebufferTexture2D": (None, U, U, U, U, I),
            "GenRenderbuffers": (None, I, C.POINTER(U)), "BindRenderbuffer": (None, U, U),
            "RenderbufferStorage": (None, U, U, I, I), "FramebufferRenderbuffer": (None, U, U, U, U),
            "CheckFramebufferStatus": (U, U),
            "Clear": (None, U), "DrawArrays": (None, U, I, I),
            "ReadPixels": (None, I, I, I, I, U, U, V),
        }
        for name, signature in bindings.items():
            setattr(self, name, function(api, "gl" + name, *signature))

        self.sky = self.program(SKY_VERTEX, (HERE / "sky.glsl").read_text())
        self.objects = self.program(OBJECT_VERTEX, (HERE / "objects.glsl").read_text())
        self.Viewport(0, 0, width, height)
        self.framebuffer = np.empty((height, width, 4), dtype=np.uint8)
        self.object_arrays = {}
        self.empty = U()
        self.GenVertexArrays(1, C.byref(self.empty))
        self.moving = self.upload(np.zeros(10, dtype=np.float32), mode=0x88E0)
        self.reflection_width = max(1, width // 2)
        self.reflection_height = max(1, height // 2)
        self.reflection_buffer, self.reflection_texture, self.reflection_depth = self.make_reflection_buffer()

    def make_reflection_buffer(self):
        """Allocate the half-resolution, mirrored camera pass used by the water."""
        target, texture, depth = U(), U(), U()
        self.GenFramebuffers(1, C.byref(target))
        self.BindFramebuffer(0x8D40, target)
        self.GenTextures(1, C.byref(texture))
        self.BindTexture(0x0DE1, texture)
        self.TexImage2D(0x0DE1, 0, 0x8058, self.reflection_width, self.reflection_height,
                        0, 0x1908, 0x1401, None)
        for parameter, value in ((0x2800, 0x2601), (0x2801, 0x2601), (0x2802, 0x812F), (0x2803, 0x812F)):
            self.TexParameteri(0x0DE1, parameter, value)
        self.FramebufferTexture2D(0x8D40, 0x8CE0, 0x0DE1, texture, 0)
        self.GenRenderbuffers(1, C.byref(depth))
        self.BindRenderbuffer(0x8D41, depth)
        self.RenderbufferStorage(0x8D41, 0x81A5, self.reflection_width, self.reflection_height)
        self.FramebufferRenderbuffer(0x8D40, 0x8D00, 0x8D41, depth)
        if self.CheckFramebufferStatus(0x8D40) != 0x8CD5:
            raise RuntimeError("Could not allocate the water reflection pass.")
        self.BindFramebuffer(0x8D40, 0)
        return target, texture, depth

    def compiler_log(self, subject, getter):
        buffer = C.create_string_buffer(2048)
        getter(subject, len(buffer), None, buffer)
        return buffer.value.decode(errors="replace")

    def shader(self, kind, source):
        shader = self.CreateShader(kind)
        strings = (S * 1)(source.encode())
        self.ShaderSource(shader, 1, strings, None)
        self.CompileShader(shader)
        success = I()
        self.GetShaderiv(shader, 0x8B81, C.byref(success))
        if not success.value:
            raise RuntimeError(self.compiler_log(shader, self.GetShaderInfoLog))
        return shader

    def program(self, vertex, fragment):
        shaders = (self.shader(0x8B31, vertex), self.shader(0x8B30, fragment))
        program = self.CreateProgram()
        for shader in shaders:
            self.AttachShader(program, shader)
        self.LinkProgram(program)
        success = I()
        self.GetProgramiv(program, 0x8B82, C.byref(success))
        if not success.value:
            raise RuntimeError(self.compiler_log(program, self.GetProgramInfoLog))
        for shader in shaders:
            self.DeleteShader(shader)
        return program

    @lru_cache(maxsize=None)
    def uniform(self, program, name):
        return self.GetUniformLocation(program, name.encode())

    def vector(self, program, name, vector):
        self.Uniform3f(self.uniform(program, name), *vector)

    def camera(self, program, eye, forward, right, up):
        for name, value in (("eye", eye), ("forward", forward), ("right", right), ("up", up)):
            self.vector(program, name, value)
        self.Uniform1f(self.uniform(program, "aspect"), self.width / self.height)
        self.Uniform1f(self.uniform(program, "focal"), .405)

    def upload(self, data, mode=0x88E4):
        array, buffer = U(), U()
        self.GenVertexArrays(1, C.byref(array))
        self.GenBuffers(1, C.byref(buffer))
        self.BindVertexArray(array)
        self.BindBuffer(0x8892, buffer)
        self.BufferData(0x8892, data.nbytes, data.ctypes.data, mode)
        for location, size, offset in ((0, 3, 0), (1, 3, 12), (2, 3, 24), (3, 1, 36)):
            self.EnableVertexAttribArray(location)
            self.VertexAttribPointer(location, size, 0x1406, 0, 40, V(offset))
        return array, buffer, data.size // 10

    def draw_objects(self, camera, chapter, scene, traveler_vertices):
        self.UseProgram(self.objects)
        self.camera(self.objects, *camera)
        for name, value in (("rock", scene.rock), ("grass", scene.grass), ("sand", scene.sand),
                            ("sunTint", scene.sun_tint), ("mist", scene.mist),
                            ("sun", unit(scene.sun))):
            self.vector(self.objects, name, value)
        self.Uniform1i(self.uniform(self.objects, "chapter"), chapter)
        array, _, num_vertices = self.object_arrays[chapter]
        self.BindVertexArray(array)
        self.DrawArrays(4, 0, num_vertices)
        array, _, _ = self.moving
        self.BindVertexArray(array)
        self.DrawArrays(4, 0, traveler_vertices)

    def frame(self, second):
        chapter, craft, eye, target = position(second)
        scene = SCENES[chapter]
        if chapter not in self.object_arrays:
            self.object_arrays[chapter] = self.upload(geography(chapter))
        forward = unit(target - eye)
        right = unit(np.cross(forward, (0., 1., 0.)))
        up = unit(np.cross(right, forward))
        people = travelers(second, craft, chapter)
        _, buffer, _ = self.moving
        self.BindBuffer(0x8892, buffer)
        self.BufferData(0x8892, people.nbytes, people.ctypes.data, 0x88E0)
        traveler_vertices = people.size // 10

        self.BindFramebuffer(0x8D40, self.reflection_buffer)
        self.Viewport(0, 0, self.reflection_width, self.reflection_height)
        self.ClearColor(0., 0., 0., 0.)
        self.Clear(0x00004000 | 0x00000100)
        self.Enable(0x0B71)
        mirror = np.array((1., -1., 1.))
        self.draw_objects((eye * mirror, forward * mirror, right * mirror, up * mirror),
                          chapter, scene, traveler_vertices)
        self.BindFramebuffer(0x8D40, 0)
        self.Viewport(0, 0, self.width, self.height)

        self.Clear(0x00004000 | 0x00000100)
        self.Disable(0x0B71)
        self.UseProgram(self.sky)
        self.camera(self.sky, eye, forward, right, up)
        for name, value in (("skyHigh", scene.sky_high), ("skyLow", scene.sky_low),
                            ("sunTint", scene.sun_tint), ("seaDeep", scene.sea_deep),
                            ("seaShallow", scene.sea_shallow), ("mist", scene.mist),
                            ("sun", unit(scene.sun))):
            self.vector(self.sky, name, value)
        self.Uniform1f(self.uniform(self.sky, "clock"), second)
        self.Uniform1i(self.uniform(self.sky, "chapter"), chapter)
        self.Uniform1i(self.uniform(self.sky, "reflectionMap"), 0)
        self.BindTexture(0x0DE1, self.reflection_texture)
        self.Uniform2f(self.uniform(self.sky, "boat"), craft[0], craft[2])
        self.BindVertexArray(self.empty)
        self.DrawArrays(4, 0, 3)

        self.Enable(0x0B71)
        self.draw_objects((eye, forward, right, up), chapter, scene, traveler_vertices)

        self.ReadPixels(0, 0, self.width, self.height, 0x1908, 0x1401, self.framebuffer.ctypes.data)
        return np.ascontiguousarray(self.framebuffer[::-1, :, :3])
